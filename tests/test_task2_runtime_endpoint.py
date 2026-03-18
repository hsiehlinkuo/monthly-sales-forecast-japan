import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app


class Task2RuntimeEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_runtime_endpoint_returns_runtime_status(self):
        mocked = {
            "service_initialized": False,
            "warmup": {
                "state": "idle",
                "error": None,
                "attempts": 0,
                "started_at": None,
                "finished_at": None,
                "service_initialized": False,
            },
            "latest_prediction_metrics": None,
        }

        with patch(
            "api.routers.task2_newstore.get_task2_runtime_status",
            return_value=mocked,
        ):
            resp = self.client.get("/api/v1/newstore/runtime")

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertFalse(payload["service_initialized"])
        self.assertEqual(payload["warmup"]["state"], "idle")
        self.assertIsNone(payload["latest_prediction_metrics"])


if __name__ == "__main__":
    unittest.main()
