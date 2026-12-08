"""Training and comparative evaluation pipeline for WaterLens PPO RL Irrigation Agent."""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv
import torch

from .env import WaterLensIrrigationEnv


def _evaluate_policy(
    policy_fn: Callable[[np.ndarray, int], int],
    seeds: List[int],
    episode_days: int = 90,
) -> Dict:
    """Evaluate an irrigation policy deterministically across held-out weather episodes."""
    rewards: List[float] = []
    water_totals: List[float] = []
    runtime_totals: List[int] = []
    stress_days_list: List[int] = []
    overwater_days_list: List[int] = []
    optimal_day_ratios: List[float] = []
    moistures: List[float] = []

    for seed in seeds:
        env = WaterLensIrrigationEnv(episode_days=episode_days, use_safety_shield=True)
        obs, _ = env.reset(seed=seed)
        ep_reward = 0.0
        optimal_days = 0
        done = False
        day_idx = 0

        while not done:
            action = policy_fn(obs, day_idx)
            obs, reward, terminated, truncated, info = env.step(action)
            ep_reward += reward
            m = info["moisture"]
            moistures.append(m)
            if 35.0 <= m <= 65.0:
                optimal_days += 1
            day_idx += 1
            done = terminated or truncated

        rewards.append(ep_reward)
        water_totals.append(env.total_irrigation_mm)
        runtime_totals.append(env.total_runtime_min)
        stress_days_list.append(env.stress_days)
        overwater_days_list.append(env.overwater_days)
        optimal_day_ratios.append(optimal_days / max(episode_days, 1))

    mean_stress_days = float(np.mean(stress_days_list))
    stress_prevention_pct = (1.0 - mean_stress_days / max(episode_days, 1)) * 100.0

    return {
        "mean_reward": round(float(np.mean(rewards)), 2),
        "std_reward": round(float(np.std(rewards)), 2),
        "mean_water_mm": round(float(np.mean(water_totals)), 2),
        "mean_pump_runtime_min": round(float(np.mean(runtime_totals)), 1),
        "mean_stress_days": round(mean_stress_days, 2),
        "stress_prevention_pct": round(stress_prevention_pct, 2),
        "mean_overwater_days": round(float(np.mean(overwater_days_list)), 2),
        "optimal_zone_pct": round(float(np.mean(optimal_day_ratios)) * 100.0, 2),
        "mean_soil_moisture": round(float(np.mean(moistures)), 2),
    }


def train_and_evaluate(
    artifacts_dir: str,
    total_timesteps: int = 35000,
    episode_days: int = 90,
    n_eval_episodes: int = 15,
    seed: int = 42,
) -> Tuple[Path, Path, Dict]:
    """Train PPO agent with Stable-Baselines3 and benchmark against baseline controllers."""
    torch.manual_seed(seed)
    np.random.seed(seed)

    artifacts_path = Path(artifacts_dir)
    artifacts_path.mkdir(parents=True, exist_ok=True)
    model_path = artifacts_path / "ppo_irrigation.zip"
    report_path = artifacts_path / "rl_irrigation_eval.json"

    def make_env():
        env = WaterLensIrrigationEnv(episode_days=episode_days, use_safety_shield=True)
        return Monitor(env)

    vec_env = DummyVecEnv([make_env])
    t0 = time.perf_counter()

    model = PPO(
        policy="MlpPolicy",
        env=vec_env,
        learning_rate=3e-4,
        n_steps=720,
        batch_size=90,
        n_epochs=10,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        ent_coef=0.01,
        policy_kwargs={"net_arch": [64, 64]},
        seed=seed,
        verbose=0,
        device="cpu",
    )
    model.learn(total_timesteps=total_timesteps)
    train_duration_s = round(time.perf_counter() - t0, 2)
    model.save(str(model_path))

    eval_seeds = [1000 + i for i in range(n_eval_episodes)]

    # 1. Trained PPO Agent
    def ppo_policy(obs: np.ndarray, _day: int) -> int:
        action, _ = model.predict(obs, deterministic=True)
        return int(action)

    ppo_metrics = _evaluate_policy(ppo_policy, eval_seeds, episode_days=episode_days)

    # 2. Conventional Fixed Timer Baseline (Standard 12mm irrigation every 2 days)
    def timer_policy(_obs: np.ndarray, day: int) -> int:
        return 2 if day % 2 == 0 else 0

    timer_metrics = _evaluate_policy(timer_policy, eval_seeds, episode_days=episode_days)

    # 3. Simple Rule-Based Threshold Controller
    def threshold_policy(obs: np.ndarray, _day: int) -> int:
        moisture = float(obs[0])
        if moisture < 32.0:
            return 3
        if moisture < 40.0:
            return 2
        if moisture < 44.0:
            return 1
        return 0

    threshold_metrics = _evaluate_policy(threshold_policy, eval_seeds, episode_days=episode_days)

    water_saved_vs_timer_pct = (
        (timer_metrics["mean_water_mm"] - ppo_metrics["mean_water_mm"])
        / max(timer_metrics["mean_water_mm"], 1e-6)
    ) * 100.0
    runtime_saved_vs_timer_pct = (
        (timer_metrics["mean_pump_runtime_min"] - ppo_metrics["mean_pump_runtime_min"])
        / max(timer_metrics["mean_pump_runtime_min"], 1e-6)
    ) * 100.0

    report = {
        "model_name": "WaterLens PPO Irrigation Policy",
        "algorithm": "PPO (Actor-Critic MLP [64, 64])",
        "framework": f"Stable-Baselines3 + PyTorch {torch.__version__}",
        "environment": "WaterLensIrrigationEnv (FAO-56 Penman-Monteith)",
        "training": {
            "total_timesteps": total_timesteps,
            "episode_days": episode_days,
            "duration_seconds": train_duration_s,
            "seed": seed,
        },
        "eval_episodes": n_eval_episodes,
        "benchmarks": {
            "ppo_agent": ppo_metrics,
            "fixed_timer_baseline": timer_metrics,
            "threshold_rule_baseline": threshold_metrics,
        },
        "comparison_vs_timer": {
            "water_saved_pct": round(water_saved_vs_timer_pct, 2),
            "pump_runtime_reduction_pct": round(runtime_saved_vs_timer_pct, 2),
            "reward_gain": round(ppo_metrics["mean_reward"] - timer_metrics["mean_reward"], 2),
        },
        "checkpoint_path": str(model_path),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }

    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"[RLIrrigation] Eval Complete ({n_eval_episodes} x {episode_days}d) -> "
        f"PPO Reward={ppo_metrics['mean_reward']} (Timer={timer_metrics['mean_reward']}), "
        f"Water Saved={water_saved_vs_timer_pct:.1f}%, "
        f"Stress-Free={ppo_metrics['stress_prevention_pct']:.1f}%"
    )
    return model_path, report_path, report


def main() -> None:
    base_ml = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Train & evaluate WaterLens PPO RL Irrigation Agent")
    parser.add_argument("--artifacts-dir", default=str(base_ml / "artifacts"))
    parser.add_argument("--timesteps", type=int, default=35000)
    parser.add_argument("--episode-days", type=int, default=90)
    parser.add_argument("--eval-episodes", type=int, default=15)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    train_and_evaluate(
        artifacts_dir=args.artifacts_dir,
        total_timesteps=args.timesteps,
        episode_days=args.episode_days,
        n_eval_episodes=args.eval_episodes,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
