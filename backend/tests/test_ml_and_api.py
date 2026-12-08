"""Automated test suite for WaterLens ML/RL models and FastAPI backend."""

import base64
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import torch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import Base, get_db  # noqa: E402
from main import app  # noqa: E402
from ml.crop_doctor.model import build_crop_doctor_model  # noqa: E402
from ml.crop_doctor.pathology_kb import PATHOLOGY_CLASSES  # noqa: E402
from ml.rl_irrigation.env import WaterLensIrrigationEnv  # noqa: E402


def _make_dummy_leaf_png_bytes() -> bytes:
    img = Image.new("RGB", (160, 160), color=(48, 128, 42))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestWaterLensMLAndAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp_dir = tempfile.TemporaryDirectory()
        test_db_path = Path(cls._tmp_dir.name) / "test_waterlens.db"
        cls._engine = create_engine(
            f"sqlite:///{test_db_path}", connect_args={"check_same_thread": False}
        )
        cls._SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls._engine)
        Base.metadata.create_all(bind=cls._engine)

        def override_get_db():
            db = cls._SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        cls._engine.dispose()
        cls._tmp_dir.cleanup()

    def test_leaf_pathology_net_forward(self) -> None:
        model = build_crop_doctor_model(PATHOLOGY_CLASSES)
        model.eval()
        x = torch.randn(2, 3, 160, 160)
        with torch.no_grad():
            logits = model(x)
        self.assertEqual(logits.shape, (2, len(PATHOLOGY_CLASSES)))

    def test_irrigation_env_step_and_safety(self) -> None:
        env = WaterLensIrrigationEnv(episode_days=10, use_safety_shield=True)
        obs, _ = env.reset(seed=7)
        self.assertEqual(obs.shape, (5,))
        env.moisture = 82.0
        next_obs, reward, terminated, truncated, info = env.step(3)
        self.assertEqual(next_obs.shape, (5,))
        self.assertIsInstance(reward, float)
        self.assertFalse(terminated)
        self.assertFalse(truncated)
        self.assertTrue(info["overridden"])
        self.assertEqual(info["irrigation_mm"], 0.0)

    def test_health_and_ml_endpoints(self) -> None:
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["models_loaded"]["crop_doctor_cnn"])
        self.assertTrue(body["models_loaded"]["rl_irrigation_ppo"])

        status_resp = self.client.get("/api/ml/status")
        self.assertEqual(status_resp.status_code, 200)
        self.assertTrue(status_resp.json()["crop_doctor_cnn"]["loaded"])
        self.assertTrue(status_resp.json()["rl_irrigation_ppo"]["loaded"])

        metrics_resp = self.client.get("/api/ml/metrics")
        self.assertEqual(metrics_resp.status_code, 200)
        metrics = metrics_resp.json()
        self.assertIn("crop_doctor", metrics)
        self.assertIn("rl_irrigation", metrics)
        self.assertGreaterEqual(metrics["crop_doctor"]["test_metrics"]["accuracy"], 0.80)

    def test_crop_health_base64_and_upload(self) -> None:
        png_bytes = _make_dummy_leaf_png_bytes()
        b64 = "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")

        res = self.client.post(
            "/api/ai/crop-health",
            json={"symptoms": "", "image_base64": b64, "language": "en"},
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["inference_source"], "pytorch_cnn")
        self.assertIn(data["disease_key"], PATHOLOGY_CLASSES)
        self.assertEqual(len(data["top_predictions"]), 3)
        self.assertGreaterEqual(len(data["preventive_measures"]), 1)

        upload_res = self.client.post(
            "/api/ai/crop-health/upload",
            data={"language": "hi", "symptoms": ""},
            files={"file": ("leaf.png", png_bytes, "image/png")},
        )
        self.assertEqual(upload_res.status_code, 200)
        self.assertEqual(upload_res.json()["inference_source"], "pytorch_cnn")

        hist_res = self.client.get("/api/ai/crop-health/history")
        self.assertEqual(hist_res.status_code, 200)
        self.assertGreaterEqual(len(hist_res.json()), 2)

    def test_rl_agent_predict_simulate_and_sensor_ingest(self) -> None:
        pred_res = self.client.post(
            "/api/agent/predict",
            json={
                "moisture": 26.0,
                "temperature": 36.0,
                "humidity": 35.0,
                "rain_forecast": 0.0,
                "kc": 1.0,
                "zone": "Zone 1",
            },
        )
        self.assertEqual(pred_res.status_code, 200)
        pred = pred_res.json()
        self.assertEqual(pred["inference_source"], "ppo_rl_policy")
        self.assertIn(pred["action_id"], [0, 1, 2, 3])
        self.assertFalse(pred["safety_overridden"])

        rain_res = self.client.post(
            "/api/agent/predict",
            json={
                "moisture": 30.0,
                "temperature": 27.0,
                "humidity": 88.0,
                "rain_forecast": 25.0,
                "kc": 0.9,
                "zone": "Zone 2",
            },
        )
        self.assertEqual(rain_res.status_code, 200)
        self.assertEqual(rain_res.json()["action_id"], 0)
        self.assertTrue(rain_res.json()["safety_overridden"])

        sim_res = self.client.post("/api/agent/simulate", json={"days": 10, "seed": 42})
        self.assertEqual(sim_res.status_code, 200)
        self.assertEqual(len(sim_res.json()["trajectory"]), 10)

        ingest_res = self.client.post(
            "/api/sensors/ingest",
            json={"moisture": 39.5, "temperature": 29.5, "humidity": 62.0, "zone": "Zone 3"},
        )
        self.assertEqual(ingest_res.status_code, 200)
        self.assertIn("rl_decision", ingest_res.json())

        stats_res = self.client.get("/api/stats")
        self.assertEqual(stats_res.status_code, 200)
        self.assertEqual(stats_res.json()["avg_moisture"], 39.5)

        logs_res = self.client.get("/api/agent/logs")
        self.assertEqual(logs_res.status_code, 200)
        self.assertGreaterEqual(len(logs_res.json()), 3)


if __name__ == "__main__":
    unittest.main()
