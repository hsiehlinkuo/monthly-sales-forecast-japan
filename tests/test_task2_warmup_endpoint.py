import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app


class Task2WarmupEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_warmup_endpoint_starts_background_warmup(self):
        with patch(
            "api.routers.task2_newstore.start_task2_warmup",
            return_value=True,
        ) as mock_start, patch(
            "api.routers.task2_newstore.get_task2_runtime_status",
            return_value={
                "service_initialized": False,
                "warmup": {"state": "running", "attempts": 1},
                "latest_prediction_metrics": None,
            },
        ):
            resp = self.client.post("/api/v1/newstore/warmup?force=true")

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["started"])
        self.assertEqual(payload["warmup"]["state"], "running")
        self.assertIn("latest_prediction_metrics", payload)
        mock_start.assert_called_once_with(force=True, background=True)


if __name__ == "__main__":
    unittest.main()
