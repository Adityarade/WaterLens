"""PyTorch Deep Vision CNN for WaterLens Crop Pathology Classification."""

from typing import List, Optional
import torch
import torch.nn as nn

from .pathology_kb import PATHOLOGY_CLASSES


class SqueezeExcite(nn.Module):
    """Lightweight channel attention block for lesion/color emphasis."""

    def __init__(self, channels: int, reduction: int = 4) -> None:
        super().__init__()
        hidden = max(4, channels // reduction)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.fc = nn.Sequential(
            nn.Linear(channels, hidden, bias=False),
            nn.SiLU(inplace=True),
            nn.Linear(hidden, channels, bias=False),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, c, _, _ = x.shape
        scale = self.pool(x).view(b, c)
        scale = self.fc(scale).view(b, c, 1, 1)
        return x * scale


class ResidualConvBlock(nn.Module):
    """Depthwise-separable residual block with Squeeze-and-Excitation."""

    def __init__(self, in_ch: int, out_ch: int, stride: int = 1) -> None:
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_ch, in_ch, kernel_size=3, stride=stride, padding=1, groups=in_ch, bias=False),
            nn.BatchNorm2d(in_ch),
            nn.SiLU(inplace=True),
            nn.Conv2d(in_ch, out_ch, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.SiLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, stride=1, padding=1, groups=out_ch, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.Conv2d(out_ch, out_ch, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_ch),
        )
        self.se = SqueezeExcite(out_ch)
        self.act = nn.SiLU(inplace=True)

        if stride != 1 or in_ch != out_ch:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_ch, out_ch, kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_ch),
            )
        else:
            self.shortcut = nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.se(self.conv(x)) + self.shortcut(x)
        return self.act(out)


class LeafPathologyNet(nn.Module):
    """
    Multi-scale PyTorch CNN for 224x224 RGB crop leaf pathology classification.

    Combines a fast convolutional stem, 4 residual SE stages, and a dual
    (global average + global max) pooling head to capture both diffuse chlorosis
    and localized necrotic lesions/pustules.
    """

    def __init__(self, num_classes: int = len(PATHOLOGY_CLASSES), dropout: float = 0.25) -> None:
        super().__init__()
        self.stem = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, stride=2, padding=1, bias=False),
            nn.BatchNorm2d(32),
            nn.SiLU(inplace=True),
        )
        self.stage1 = ResidualConvBlock(32, 48, stride=2)
        self.stage2 = ResidualConvBlock(48, 96, stride=2)
        self.stage3 = ResidualConvBlock(96, 160, stride=2)
        self.stage4 = ResidualConvBlock(160, 224, stride=2)

        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.max_pool = nn.AdaptiveMaxPool2d(1)

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.LayerNorm(224 * 2),
            nn.Dropout(p=dropout),
            nn.Linear(224 * 2, 128),
            nn.SiLU(inplace=True),
            nn.Dropout(p=dropout * 0.5),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.stem(x)
        x = self.stage1(x)
        x = self.stage2(x)
        x = self.stage3(x)
        x = self.stage4(x)
        avg_feat = self.avg_pool(x)
        max_feat = self.max_pool(x)
        feat = torch.cat([avg_feat, max_feat], dim=1)
        return self.classifier(feat)


def build_crop_doctor_model(
    classes: Optional[List[str]] = None,
    dropout: float = 0.25,
) -> LeafPathologyNet:
    """Factory to instantiate LeafPathologyNet for the target classes."""
    class_list = classes or PATHOLOGY_CLASSES
    return LeafPathologyNet(num_classes=len(class_list), dropout=dropout)
