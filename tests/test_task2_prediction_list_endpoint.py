import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app


class Task2PredictionListEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_predictions_endpoint_normalizes_legacy_location_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            sample = {
                "prediction_info": {"store_id": "NS_legacy_1", "prediction_time": "2026-01-01T00:00:00"},
                "prediction_results": {"top1_prediction": "12345"},
                "input_data": {
                    "location": {"lat": 35.123, "lon": 139.456},
                    "characteristics": {"store_location": "駅前"},
                },
            }
            with open(root / "NS_legacy_1.json", "w", encoding="utf-8") as f:
                json.dump(sample, f, ensure_ascii=False)

            with patch("api.service_layer.task2_service.TASK2_PREDICTIONS_ROOT", root):
                resp = self.client.get("/api/v1/newstore/predictions")

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["predictions"][0]["store_id"], "NS_legacy_1")
        self.assertEqual(payload["predictions"][0]["top1_prediction"], 12345.0)
        self.assertEqual(payload["predictions"][0]["location"]["latitude"], 35.123)
        self.assertEqual(payload["predictions"][0]["location"]["longitude"], 139.456)


if __name__ == "__main__":
    unittest.main()
