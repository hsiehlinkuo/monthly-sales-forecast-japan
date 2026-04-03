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
                "reasoning": "full reasoning text",
            }
            with open(root / "NS_legacy_1.json", "w", encoding="utf-8") as f:
                json.dump(sample, f, ensure_ascii=False)

            with patch("api.service_layer.task2_service.TASK2_PREDICTIONS_ROOT", root):
                resp = self.client.get("/api/v1/newstore/predictions")

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["storeId"], "NS_legacy_1")
        self.assertEqual(payload[0]["storeName"], "NS_legacy_1")
        self.assertEqual(payload[0]["top1Prediction"], 12345.0)
        self.assertEqual(payload[0]["generatedAt"], "2026-01-01T00:00:00")
        self.assertEqual(payload[0]["latitude"], 35.123)
        self.assertEqual(payload[0]["longitude"], 139.456)
        self.assertEqual(payload[0]["storeLocation"], "駅前")
        self.assertEqual(payload[0]["reasoning"], "full reasoning text")

    def test_delete_prediction_endpoint_removes_prediction_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            sample = {
                "prediction_info": {"store_id": "NS_legacy_1", "prediction_time": "2026-01-01T00:00:00"},
                "prediction_results": {"top1_prediction": "12345"},
            }
            with open(root / "NS_legacy_1.json", "w", encoding="utf-8") as f:
                json.dump(sample, f, ensure_ascii=False)

            with patch("api.service_layer.task2_service.TASK2_PREDICTIONS_ROOT", root):
                resp = self.client.delete("/api/v1/newstore/predictions/NS_legacy_1")

        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["deleted"])
        self.assertEqual(resp.json()["store_id"], "NS_legacy_1")


if __name__ == "__main__":
    unittest.main()
