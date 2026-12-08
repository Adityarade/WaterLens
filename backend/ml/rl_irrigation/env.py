"""Gymnasium soil water balance and FAO-56 Penman-Monteith irrigation environment."""

import math
from typing import Any, Dict, Optional, Tuple

import gymnasium as gym
from gymnasium import spaces
import numpy as np

ACTION_SPECS: Dict[int, Dict[str, Any]] = {
    0: {"name": "Hold / No-Op", "irrigation_mm": 0.0, "runtime_min": 0},
    1: {"name": "Pulse Irrigation", "irrigation_mm": 5.0, "runtime_min": 15},
    2: {"name": "Standard Irrigation", "irrigation_mm": 12.0, "runtime_min": 30},
    3: {"name": "Deep Irrigation", "irrigation_mm": 25.0, "runtime_min": 60},
}


def estimate_et0_penman_monteith(
    temperature_c: float,
    humidity_pct: float,
    wind_u2: float = 2.0,
    solar_rn: float = 13.5,
) -> float:
    """
    Compute daily reference evapotranspiration ET0 (mm/day) using FAO-56 Penman-Monteith.
    """
    t = float(np.clip(temperature_c, 5.0, 52.0))
    rh = float(np.clip(humidity_pct, 5.0, 100.0))

    # Saturation & actual vapor pressure (kPa)
    es = 0.6108 * math.exp((17.27 * t) / (t + 237.3))
    ea = es * (rh / 100.0)
    vpd = max(0.0, es - ea)

    # Slope of saturation vapor pressure curve (Delta) and psychrometric constant (gamma)
    delta = (4098.0 * es) / ((t + 237.3) ** 2)
    gamma = 0.0665  # sea-level approximation (kPa/C)

    num = 0.408 * delta * solar_rn + gamma * (900.0 / (t + 273.0)) * wind_u2 * vpd
    den = delta + gamma * (1.0 + 0.34 * wind_u2)
    return float(max(0.5, num / max(den, 1e-6)))


def apply_safety_shield(
    proposed_action: int,
    moisture_pct: float,
    rain_forecast_mm: float,
) -> Tuple[int, bool, Optional[str]]:
    """
    Deterministic safety wrapper from docs/ml_engine.md:
    - Override to Hold (0) if soil moisture > 75% (root hypoxia prevention)
    - Override to Hold (0) if rain forecast > 15mm (leaching/wastage prevention)
    """
    if proposed_action > 0 and moisture_pct > 75.0:
        return 0, True, "Safety override: Soil moisture exceeds 75% saturation threshold."
    if proposed_action > 0 and rain_forecast_mm > 15.0:
        return 0, True, "Safety override: Heavy rainfall (>15mm) forecasted within 24h."
    return proposed_action, False, None


class WaterLensIrrigationEnv(gym.Env):
    """
    Closed-loop precision irrigation Gymnasium environment.

    Observation Space (5D float32):
      [0] Soil Moisture (%)          : 0.0 - 100.0
      [1] Ambient Temperature (C)    : 10.0 - 50.0
      [2] Relative Humidity (%)      : 10.0 - 100.0
      [3] Rainfall Forecast 24h (mm) : 0.0 - 50.0
      [4] Crop Growth Coefficient Kc : 0.4 - 1.2

    Action Space (Discrete 4):
      0 -> Hold (0 mm)
      1 -> Pulse Irrigation (5 mm)
      2 -> Standard Irrigation (12 mm)
      3 -> Deep Irrigation (25 mm)
    """

    metadata = {"render_modes": []}

    def __init__(self, episode_days: int = 90, use_safety_shield: bool = True) -> None:
        super().__init__()
        self.episode_days = episode_days
        self.use_safety_shield = use_safety_shield

        low = np.array([0.0, 10.0, 10.0, 0.0, 0.4], dtype=np.float32)
        high = np.array([100.0, 50.0, 100.0, 50.0, 1.2], dtype=np.float32)
        self.observation_space = spaces.Box(low=low, high=high, dtype=np.float32)
        self.action_space = spaces.Discrete(4)

        self.day = 0
        self.moisture = 48.0
        self.temperature = 29.0
        self.humidity = 58.0
        self.rain_forecast = 0.0
        self.kc = 0.7
        self.total_irrigation_mm = 0.0
        self.total_runtime_min = 0
        self.stress_days = 0
        self.overwater_days = 0

    def _compute_kc(self, day: int) -> float:
        """Phenological crop coefficient curve (initial -> mid-season -> late)."""
        progress = day / max(self.episode_days, 1)
        if progress < 0.25:
            return 0.45 + 0.35 * (progress / 0.25)
        if progress < 0.75:
            return 0.8 + 0.38 * math.sin(math.pi * (progress - 0.25) / 0.5)
        return max(0.55, 1.0 - 0.45 * ((progress - 0.75) / 0.25))

    def _sample_weather(self) -> Tuple[float, float, float]:
        """Generate realistic correlated semi-arid/monsoon weather steps."""
        seasonal_wave = math.sin(2.0 * math.pi * (self.day / max(self.episode_days, 1)))
        temp = float(np.clip(29.5 + 4.5 * seasonal_wave + self.np_random.normal(0.0, 2.8), 14.0, 46.0))
        humidity = float(np.clip(58.0 - 1.4 * (temp - 29.0) + self.np_random.normal(0.0, 9.0), 18.0, 96.0))
        # Intermittent rain showers, more likely at high humidity
        rain_prob = 0.22 if humidity > 70.0 else 0.08
        if self.np_random.random() < rain_prob:
            rain_forecast = float(np.clip(self.np_random.exponential(11.0), 1.5, 45.0))
        else:
            rain_forecast = 0.0
        return temp, humidity, rain_forecast

    def _get_obs(self) -> np.ndarray:
        return np.array(
            [self.moisture, self.temperature, self.humidity, self.rain_forecast, self.kc],
            dtype=np.float32,
        )

    def reset(
        self,
        *,
        seed: Optional[int] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        super().reset(seed=seed)
        self.day = 0
        self.moisture = float(self.np_random.uniform(38.0, 56.0))
        self.temperature, self.humidity, self.rain_forecast = self._sample_weather()
        self.kc = self._compute_kc(self.day)
        self.total_irrigation_mm = 0.0
        self.total_runtime_min = 0
        self.stress_days = 0
        self.overwater_days = 0
        return self._get_obs(), {}

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        raw_action = int(action)
        if self.use_safety_shield:
            safe_action, overridden, override_reason = apply_safety_shield(
                raw_action, self.moisture, self.rain_forecast
            )
        else:
            safe_action, overridden, override_reason = raw_action, False, None

        spec = ACTION_SPECS[safe_action]
        irrigation_mm = float(spec["irrigation_mm"])
        runtime_min = int(spec["runtime_min"])

        # Realized rainfall tracks forecast with small weather uncertainty
        actual_rain_mm = (
            float(np.clip(self.rain_forecast * self.np_random.uniform(0.75, 1.15), 0.0, 50.0))
            if self.rain_forecast > 0
            else 0.0
        )

        # Soil physics & FAO-56 ET0
        solar_rn = 16.0 if self.rain_forecast == 0 else 9.5
        et0 = estimate_et0_penman_monteith(self.temperature, self.humidity, solar_rn=solar_rn)
        etc = self.kc * et0

        # Conversion from net mm to volumetric root-zone % (~1.1% per mm effective infiltration)
        infiltration_factor = 1.05
        deep_percolation = max(0.0, (self.moisture + irrigation_mm + actual_rain_mm - 68.0) * 0.35)
        surface_runoff = max(0.0, (irrigation_mm + actual_rain_mm - 26.0) * 0.30)

        next_moisture = (
            self.moisture
            + (irrigation_mm + actual_rain_mm - surface_runoff) * infiltration_factor
            - etc * 1.15
            - deep_percolation
        )
        self.moisture = float(np.clip(next_moisture, 5.0, 95.0))

        # Reward formulation matching docs/ml_engine.md
        # Optimal zone: 40% - 60%
        if 40.0 <= self.moisture <= 60.0:
            r_health = 3.0
        elif 32.0 <= self.moisture < 40.0 or 60.0 < self.moisture <= 70.0:
            dist = min(abs(self.moisture - 40.0), abs(self.moisture - 60.0))
            r_health = 1.5 - 0.1 * dist
        else:
            r_health = -1.5

        lambda_water = 0.12
        lambda_stress = 0.10
        theta_crit = 28.0
        drought_penalty = lambda_stress * (max(0.0, theta_crit - self.moisture) ** 2)
        water_penalty = lambda_water * irrigation_mm
        overwater_penalty = 0.25 * max(0.0, self.moisture - 72.0)

        reward = float(r_health - water_penalty - drought_penalty - overwater_penalty)

        if self.moisture < 28.0:
            self.stress_days += 1
        if self.moisture > 75.0:
            self.overwater_days += 1

        self.total_irrigation_mm += irrigation_mm
        self.total_runtime_min += runtime_min

        self.day += 1
        terminated = self.day >= self.episode_days
        truncated = False

        if not terminated:
            self.temperature, self.humidity, self.rain_forecast = self._sample_weather()
            self.kc = self._compute_kc(self.day)

        info = {
            "day": self.day,
            "moisture": round(self.moisture, 2),
            "et0": round(et0, 2),
            "etc": round(etc, 2),
            "irrigation_mm": irrigation_mm,
            "actual_rain_mm": round(actual_rain_mm, 2),
            "overridden": overridden,
            "override_reason": override_reason,
            "action_name": spec["name"],
        }
        return self._get_obs(), reward, terminated, truncated, info
