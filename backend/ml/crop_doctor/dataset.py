"""Dataset loading, realistic leaf pathology synthesis, and transforms for Crop Doctor CV."""

import math
import os
import random
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from sklearn.model_selection import train_test_split
import torch
from torch.utils.data import Dataset
from torchvision import transforms

from .pathology_kb import PATHOLOGY_CLASSES

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def get_eval_transform(image_size: int = 160) -> transforms.Compose:
    """Deterministic preprocessing transform for validation, test, and inference."""
    return transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


def get_train_transform(image_size: int = 160) -> transforms.Compose:
    """Augmented preprocessing transform for training."""
    return transforms.Compose(
        [
            transforms.Resize((image_size + 16, image_size + 16)),
            transforms.RandomResizedCrop(image_size, scale=(0.8, 1.0)),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomVerticalFlip(p=0.3),
            transforms.RandomRotation(degrees=25),
            transforms.ColorJitter(brightness=0.18, contrast=0.18, saturation=0.15, hue=0.03),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


class LeafPathologyDataset(Dataset):
    """PyTorch Dataset wrapping (image_path, class_idx) pairs."""

    def __init__(self, samples: List[Tuple[str, int]], transform: Optional[transforms.Compose] = None) -> None:
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int]:
        path, label = self.samples[idx]
        with Image.open(path) as img:
            rgb = img.convert("RGB")
            tensor = self.transform(rgb) if self.transform else transforms.ToTensor()(rgb)
        return tensor, label


def _draw_leaf_base(
    size: int,
    rng: random.Random,
    curl: bool = False,
) -> Tuple[Image.Image, np.ndarray]:
    """Render a realistic leaf blade with central midrib and lateral veins on natural soil/field backdrop."""
    # Natural soil/foliage background with subtle noise
    bg_palette = [
        (78, 64, 52),   # dark loam soil
        (108, 88, 68),  # dry sandy soil
        (60, 82, 48),   # blurred lower canopy
        (145, 140, 125),  # overcast sky / field cloth
    ]
    bg_rgb = bg_palette[rng.randrange(len(bg_palette))]
    arr = np.zeros((size, size, 3), dtype=np.uint8)
    for c in range(3):
        arr[:, :, c] = np.clip(bg_rgb[c] + rng.randint(-12, 12), 0, 255)
    img = Image.fromarray(arr, mode="RGB")

    # Leaf mask & base blade
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    cx = size * rng.uniform(0.45, 0.55)
    cy = size * rng.uniform(0.45, 0.55)
    rx = size * rng.uniform(0.30, 0.39)
    ry = size * rng.uniform(0.20, 0.30) if not curl else size * rng.uniform(0.14, 0.21)
    angle = rng.uniform(-35, 35)

    pts = []
    for k in range(36):
        theta = (2 * math.pi * k) / 36.0
        # Pointed ovate leaf contour
        taper = 1.0 - 0.28 * max(0.0, math.cos(theta))
        wobble = 1.0 + (0.09 * math.sin(theta * 5 + rng.uniform(0, 1)) if curl else 0.02 * math.sin(theta * 3))
        lx = rx * math.cos(theta) * wobble
        ly = ry * math.sin(theta) * taper * wobble
        rad = math.radians(angle)
        px = cx + lx * math.cos(rad) - ly * math.sin(rad)
        py = cy + lx * math.sin(rad) + ly * math.cos(rad)
        pts.append((px, py))

    mask_draw.polygon(pts, fill=255)

    # Chlorophyll green blade with natural gradient
    leaf_layer = Image.new("RGB", (size, size), bg_rgb)
    leaf_draw = ImageDraw.Draw(leaf_layer)
    base_g = rng.randint(105, 155)
    base_r = rng.randint(38, 72)
    base_b = rng.randint(28, 56)
    leaf_draw.polygon(pts, fill=(base_r, base_g, base_b))

    # Midrib and lateral veins
    rad = math.radians(angle)
    x0 = cx - rx * 0.9 * math.cos(rad)
    y0 = cy - rx * 0.9 * math.sin(rad)
    x1 = cx + rx * 0.9 * math.cos(rad)
    y1 = cy + rx * 0.9 * math.sin(rad)
    vein_color = (
        min(255, base_r + (55 if curl else 30)),
        min(255, base_g + (45 if curl else 25)),
        min(255, base_b + 15),
    )
    vein_width = max(2, size // 55 if curl else size // 80)
    leaf_draw.line([(x0, y0), (x1, y1)], fill=vein_color, width=vein_width)

    for v in range(-3, 4):
        if v == 0:
            continue
        t = 0.5 + v * 0.12
        vx0 = x0 + (x1 - x0) * t
        vy0 = y0 + (y1 - y0) * t
        perp = rad + (math.pi / 3 if v % 2 == 0 else -math.pi / 3)
        vlen = ry * 0.65
        leaf_draw.line(
            [(vx0, vy0), (vx0 + vlen * math.cos(perp), vy0 + vlen * math.sin(perp))],
            fill=vein_color,
            width=max(1, size // 120),
        )

    img.paste(leaf_layer, (0, 0), mask)
    return img, np.array(mask) > 128


def _apply_pathology(img: Image.Image, leaf_mask: np.ndarray, label: str, rng: random.Random) -> Image.Image:
    """Apply characteristic visual pathology lesions/textures onto the leaf blade."""
    size = img.size[0]
    draw = ImageDraw.Draw(img, "RGBA")
    ys, xs = np.where(leaf_mask)
    if len(xs) == 0:
        return img

    def sample_leaf_point() -> Tuple[int, int]:
        idx = rng.randrange(len(xs))
        return int(xs[idx]), int(ys[idx])

    if label == "healthy":
        # Subtle natural specular highlights only
        for _ in range(rng.randint(2, 5)):
            px, py = sample_leaf_point()
            r = rng.randint(4, 12)
            draw.ellipse((px - r, py - r, px + r, py + r), fill=(120, 185, 95, 35))

    elif label == "early_blight":
        # Concentric dark brown target rings with yellow chlorotic halo
        for _ in range(rng.randint(5, 11)):
            px, py = sample_leaf_point()
            outer_r = rng.randint(max(6, size // 24), max(12, size // 11))
            # Yellow halo
            draw.ellipse((px - outer_r - 3, py - outer_r - 3, px + outer_r + 3, py + outer_r + 3), fill=(195, 185, 55, 140))
            # Dark necrotic lesion
            draw.ellipse((px - outer_r, py - outer_r, px + outer_r, py + outer_r), fill=(72, 42, 24, 225))
            # Concentric target rings
            if outer_r > 6:
                mid_r = max(3, int(outer_r * 0.6))
                draw.ellipse((px - mid_r, py - mid_r, px + mid_r, py + mid_r), outline=(45, 25, 14, 240), width=2)
                inner_r = max(2, int(outer_r * 0.28))
                draw.ellipse((px - inner_r, py - inner_r, px + inner_r, py + inner_r), fill=(50, 28, 16, 235))

    elif label == "leaf_rust":
        # Many small orange-brown powdery pustules scattered across the lamina
        for _ in range(rng.randint(28, 55)):
            px, py = sample_leaf_point()
            pr = rng.randint(2, max(3, size // 38))
            draw.ellipse((px - pr - 1, py - pr - 1, px + pr + 1, py + pr + 1), fill=(175, 130, 40, 120))
            rust_rgb = (rng.randint(175, 220), rng.randint(75, 110), rng.randint(18, 42), 235)
            draw.ellipse((px - pr, py - pr, px + pr, py + pr), fill=rust_rgb)

    elif label == "yellow_mosaic":
        # Irregular yellow-green chlorotic patches across lamina
        for _ in range(rng.randint(14, 28)):
            px, py = sample_leaf_point()
            rx = rng.randint(max(5, size // 22), max(12, size // 9))
            ry = rng.randint(max(4, size // 26), max(10, size // 11))
            yellow_rgb = (rng.randint(200, 240), rng.randint(195, 235), rng.randint(45, 85), rng.randint(155, 215))
            draw.ellipse((px - rx, py - ry, px + rx, py + ry), fill=yellow_rgb)

    elif label == "powdery_mildew":
        # Dusty white/gray talcum mycelial colonies
        for _ in range(rng.randint(8, 18)):
            px, py = sample_leaf_point()
            rx = rng.randint(max(6, size // 20), max(14, size // 9))
            ry = rng.randint(max(5, size // 24), max(12, size // 10))
            draw.ellipse((px - rx, py - ry, px + rx, py + ry), fill=(232, 235, 230, rng.randint(135, 195)))
            for _ in range(8):
                sx = px + rng.randint(-rx, rx)
                sy = py + rng.randint(-ry, ry)
                sr = rng.randint(1, 3)
                draw.ellipse((sx - sr, sy - sr, sx + sr, sy + sr), fill=(248, 250, 246, 215))

    elif label == "leaf_curl_pest":
        # Foliar chewing shot-holes (exposing dark background) + pale chlorotic margins
        for _ in range(rng.randint(7, 15)):
            px, py = sample_leaf_point()
            hr = rng.randint(max(3, size // 32), max(8, size // 14))
            # Necrotic chewed rim
            draw.ellipse((px - hr - 2, py - hr - 2, px + hr + 2, py + hr + 2), fill=(135, 110, 48, 200))
            # Dark shot-hole interior
            draw.ellipse((px - hr, py - hr, px + hr, py + hr), fill=(48, 40, 34, 245))

    # Slight camera texture / optical blur
    if rng.random() < 0.45:
        img = img.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.3, 0.9)))

    # Keep only realistic sensor grain
    arr = np.array(img).astype(np.int16)
    noise = np.random.default_rng(rng.randint(0, 100000)).integers(-6, 7, size=arr.shape)
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def ensure_synthetic_dataset(
    output_dir: str,
    samples_per_class: int = 120,
    image_size: int = 160,
    seed: int = 42,
) -> Path:
    """Generate a deterministic, reproducible leaf pathology dataset on disk if missing."""
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    for cls in PATHOLOGY_CLASSES:
        cls_dir = root / cls
        cls_dir.mkdir(parents=True, exist_ok=True)
        existing = [p for p in cls_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS]
        if len(existing) >= samples_per_class:
            continue
        for idx in range(len(existing), samples_per_class):
            img, mask = _draw_leaf_base(image_size, rng=rng, curl=(cls == "leaf_curl_pest"))
            img = _apply_pathology(img, mask, cls, rng=rng)
            img.save(cls_dir / f"{cls}_{idx:04d}.jpg", quality=92)

    return root


def load_stratified_splits(
    data_dir: str,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> Dict[str, List[Tuple[str, int]]]:
    """Load (image_path, class_idx) samples from class folders and return stratified splits."""
    root = Path(data_dir)
    samples: List[Tuple[str, int]] = []
    labels: List[int] = []

    for class_idx, class_name in enumerate(PATHOLOGY_CLASSES):
        cls_dir = root / class_name
        if not cls_dir.exists():
            continue
        for fname in sorted(os.listdir(cls_dir)):
            fpath = cls_dir / fname
            if fpath.is_file() and fpath.suffix.lower() in IMAGE_EXTENSIONS:
                samples.append((str(fpath), class_idx))
                labels.append(class_idx)

    if not samples:
        raise ValueError(f"No valid images found under {data_dir} for classes {PATHOLOGY_CLASSES}")

    train_samples, temp_samples, train_labels, temp_labels = train_test_split(
        samples,
        labels,
        test_size=val_ratio + test_ratio,
        stratify=labels,
        random_state=seed,
    )
    rel_test = test_ratio / (val_ratio + test_ratio)
    val_samples, test_samples = train_test_split(
        temp_samples,
        test_size=rel_test,
        stratify=temp_labels,
        random_state=seed,
    )

    return {
        "train": train_samples,
        "val": val_samples,
        "test": test_samples,
    }
