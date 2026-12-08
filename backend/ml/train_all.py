"""Run full model training and evaluation for all WaterLens ML/RL models."""

import argparse
from pathlib import Path

from .crop_doctor.train_and_eval import train_and_evaluate as train_crop_doctor
from .rl_irrigation.train_and_eval import train_and_evaluate as train_rl_irrigation


def main() -> None:
    base_ml = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Train & evaluate all WaterLens ML/RL models")
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--samples-per-class", type=int, default=120)
    parser.add_argument("--rl-timesteps", type=int, default=35000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    print("=== [1/2] Crop Doctor PyTorch CNN Training & Evaluation ===")
    train_crop_doctor(
        data_dir=str(base_ml / "data" / "leaf_pathology"),
        artifacts_dir=str(base_ml / "artifacts"),
        epochs=args.epochs,
        samples_per_class=args.samples_per_class,
        seed=args.seed,
    )

    print("\n=== [2/2] PPO RL Irrigation Training & Evaluation ===")
    train_rl_irrigation(
        artifacts_dir=str(base_ml / "artifacts"),
        total_timesteps=args.rl_timesteps,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
