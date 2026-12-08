"""Training and comprehensive held-out evaluation pipeline for Crop Doctor PyTorch CNN."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from .dataset import (
    LeafPathologyDataset,
    ensure_synthetic_dataset,
    get_eval_transform,
    get_train_transform,
    load_stratified_splits,
)
from .model import build_crop_doctor_model
from .pathology_kb import PATHOLOGY_CLASSES


def compute_ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error across confidence bins."""
    confidences = probs.max(axis=1)
    predictions = probs.argmax(axis=1)
    accuracies = (predictions == labels).astype(np.float64)

    bin_boundaries = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(labels)
    for i in range(n_bins):
        mask = (confidences > bin_boundaries[i]) & (confidences <= bin_boundaries[i + 1])
        if np.any(mask):
            bin_acc = accuracies[mask].mean()
            bin_conf = confidences[mask].mean()
            ece += (mask.sum() / n) * abs(bin_acc - bin_conf)
    return float(ece)


@torch.no_grad()
def evaluate_loader(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> Dict:
    """Run deterministic inference over a DataLoader and compute classification metrics."""
    model.eval()
    all_probs: List[np.ndarray] = []
    all_labels: List[np.ndarray] = []
    criterion = nn.CrossEntropyLoss()
    total_loss = 0.0
    total_items = 0
    total_infer_s = 0.0

    for x, y in loader:
        x = x.to(device)
        y = y.to(device)
        t0 = time.perf_counter()
        logits = model(x)
        total_infer_s += time.perf_counter() - t0
        loss = criterion(logits, y)
        probs = torch.softmax(logits, dim=1)

        all_probs.append(probs.cpu().numpy())
        all_labels.append(y.cpu().numpy())
        total_loss += float(loss.item()) * x.size(0)
        total_items += x.size(0)

    probs_np = np.concatenate(all_probs, axis=0)
    labels_np = np.concatenate(all_labels, axis=0)
    preds_np = probs_np.argmax(axis=1)

    acc = float(accuracy_score(labels_np, preds_np))
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        labels_np, preds_np, average="macro", zero_division=0
    )
    weighted_f1 = precision_recall_fscore_support(
        labels_np, preds_np, average="weighted", zero_division=0
    )[2]

    # Top-2 accuracy
    top2_preds = np.argsort(probs_np, axis=1)[:, -2:]
    top2_acc = float(np.mean([labels_np[i] in top2_preds[i] for i in range(len(labels_np))]))

    cm = confusion_matrix(labels_np, preds_np, labels=list(range(len(PATHOLOGY_CLASSES))))
    report = classification_report(
        labels_np,
        preds_np,
        labels=list(range(len(PATHOLOGY_CLASSES))),
        target_names=PATHOLOGY_CLASSES,
        output_dict=True,
        zero_division=0,
    )
    ece = compute_ece(probs_np, labels_np)
    avg_latency_ms = (total_infer_s / max(total_items, 1)) * 1000.0

    return {
        "loss": round(total_loss / max(total_items, 1), 4),
        "accuracy": round(acc, 4),
        "top2_accuracy": round(top2_acc, 4),
        "macro_precision": round(float(macro_p), 4),
        "macro_recall": round(float(macro_r), 4),
        "macro_f1": round(float(macro_f1), 4),
        "weighted_f1": round(float(weighted_f1), 4),
        "expected_calibration_error": round(ece, 4),
        "mean_confidence": round(float(probs_np.max(axis=1).mean()), 4),
        "avg_latency_ms": round(avg_latency_ms, 3),
        "num_samples": int(total_items),
        "confusion_matrix": cm.tolist(),
        "per_class": {
            cls: {
                "precision": round(float(report[cls]["precision"]), 4),
                "recall": round(float(report[cls]["recall"]), 4),
                "f1_score": round(float(report[cls]["f1-score"]), 4),
                "support": int(report[cls]["support"]),
            }
            for cls in PATHOLOGY_CLASSES
        },
    }


def train_and_evaluate(
    data_dir: str,
    artifacts_dir: str,
    epochs: int = 12,
    batch_size: int = 24,
    lr: float = 1.5e-3,
    image_size: int = 160,
    samples_per_class: int = 120,
    seed: int = 42,
) -> Tuple[Path, Path, Dict]:
    """Train LeafPathologyNet, select best validation checkpoint, and evaluate on test split."""
    torch.manual_seed(seed)
    np.random.seed(seed)

    dataset_root = Path(data_dir)
    if not any((dataset_root / cls).exists() for cls in PATHOLOGY_CLASSES):
        ensure_synthetic_dataset(
            str(dataset_root),
            samples_per_class=samples_per_class,
            image_size=image_size,
            seed=seed,
        )

    splits = load_stratified_splits(str(dataset_root), seed=seed)
    train_ds = LeafPathologyDataset(splits["train"], transform=get_train_transform(image_size))
    val_ds = LeafPathologyDataset(splits["val"], transform=get_eval_transform(image_size))
    test_ds = LeafPathologyDataset(splits["test"], transform=get_eval_transform(image_size))

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_crop_doctor_model(PATHOLOGY_CLASSES).to(device)
    param_count = sum(p.numel() for p in model.parameters() if p.requires_grad)

    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    artifacts_path = Path(artifacts_dir)
    artifacts_path.mkdir(parents=True, exist_ok=True)
    ckpt_path = artifacts_path / "crop_doctor_cnn.pt"
    report_path = artifacts_path / "crop_doctor_eval.json"

    best_val_f1 = -1.0
    history = []
    t_start = time.perf_counter()

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        n_seen = 0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            optimizer.step()
            running_loss += float(loss.item()) * x.size(0)
            n_seen += x.size(0)
        scheduler.step()

        train_loss = running_loss / max(n_seen, 1)
        val_metrics = evaluate_loader(model, val_loader, device)
        history.append(
            {
                "epoch": epoch,
                "train_loss": round(train_loss, 4),
                "val_loss": val_metrics["loss"],
                "val_accuracy": val_metrics["accuracy"],
                "val_macro_f1": val_metrics["macro_f1"],
            }
        )
        print(
            f"[CropDoctor] Epoch {epoch:02d}/{epochs:02d} | "
            f"train_loss={train_loss:.4f} | val_acc={val_metrics['accuracy']:.4f} | "
            f"val_f1={val_metrics['macro_f1']:.4f}"
        )

        if val_metrics["macro_f1"] >= best_val_f1:
            best_val_f1 = val_metrics["macro_f1"]
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "classes": PATHOLOGY_CLASSES,
                    "image_size": image_size,
                    "architecture": "LeafPathologyNet (Residual Depthwise-Separable CNN + SE)",
                    "param_count": param_count,
                    "best_val_macro_f1": best_val_f1,
                },
                ckpt_path,
            )

    train_duration_s = round(time.perf_counter() - t_start, 2)

    # Load best checkpoint for final held-out test evaluation
    best_ckpt = torch.load(ckpt_path, map_location=device, weights_only=True)
    model.load_state_dict(best_ckpt["model_state_dict"])
    test_metrics = evaluate_loader(model, test_loader, device)

    evaluation_report = {
        "model_name": "LeafPathologyNet",
        "architecture": "Residual Depthwise-Separable CNN + Squeeze-and-Excitation",
        "framework": f"PyTorch {torch.__version__}",
        "device": str(device),
        "trainable_parameters": param_count,
        "image_size": image_size,
        "classes": PATHOLOGY_CLASSES,
        "splits": {
            "train": len(train_ds),
            "val": len(val_ds),
            "test": len(test_ds),
        },
        "training": {
            "epochs": epochs,
            "batch_size": batch_size,
            "learning_rate": lr,
            "duration_seconds": train_duration_s,
            "best_val_macro_f1": best_val_f1,
            "history": history,
        },
        "test_metrics": test_metrics,
        "checkpoint_path": str(ckpt_path),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }

    report_path.write_text(json.dumps(evaluation_report, indent=2), encoding="utf-8")
    print(
        f"[CropDoctor] Test Evaluation Complete -> "
        f"Accuracy={test_metrics['accuracy']:.4f}, Macro-F1={test_metrics['macro_f1']:.4f}, "
        f"Top2={test_metrics['top2_accuracy']:.4f}, ECE={test_metrics['expected_calibration_error']:.4f}"
    )
    return ckpt_path, report_path, evaluation_report


def main() -> None:
    base_ml = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Train & evaluate WaterLens Crop Doctor PyTorch CNN")
    parser.add_argument("--data-dir", default=str(base_ml / "data" / "leaf_pathology"))
    parser.add_argument("--artifacts-dir", default=str(base_ml / "artifacts"))
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=24)
    parser.add_argument("--image-size", type=int, default=160)
    parser.add_argument("--samples-per-class", type=int, default=120)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    train_and_evaluate(
        data_dir=args.data_dir,
        artifacts_dir=args.artifacts_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        image_size=args.image_size,
        samples_per_class=args.samples_per_class,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
