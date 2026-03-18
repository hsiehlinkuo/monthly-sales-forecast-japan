import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from api.main import app


class _FakeFaissService:
    def get_candidate_stores(self, store_location: str, limit: int = 200):
        return [
            {
                "store_id": "s1",
                "store_name": "Test Store",
                "store_location": store_location,
                "store_type": "Building",
                "avg_sales": 123.0,
                "latitude": 0.0,
                "longitude": 0.0,
            }
        ][:limit]


class _FakeService:
    faiss_service = _FakeFaissService()


class Task2CandidateEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_candidate_endpoint_success_path(self):
        with patch("api.service_layer.task2_service._prediction_service", object()), patch(
            "api.routers.task2_newstore.get_prediction_service",
            return_value=_FakeService(),
        ):
            resp = self.client.get("/api/v1/newstore/candidate-stores/商业?limit=1")
            self.assertEqual(resp.status_code, 200)
            payload = resp.json()
            self.assertEqual(payload["store_location"], "商店街")
            self.assertEqual(payload["count"], 1)
            self.assertNotIn("degraded_mode", payload)

    def test_candidate_endpoint_degraded_when_service_unavailable(self):
        with patch(
            "api.routers.task2_newstore.get_prediction_service",
            side_effect=HTTPException(status_code=503, detail="init failed"),
        ):
            resp = self.client.get("/api/v1/newstore/candidate-stores/駅前?limit=3")
            self.assertEqual(resp.status_code, 200)
            payload = resp.json()
            self.assertTrue(payload.get("degraded_mode"))
            self.assertEqual(payload["store_location"], "駅前")
            self.assertGreaterEqual(payload["count"], 0)

    def test_candidate_endpoint_returns_503_when_degraded_loader_fails(self):
        with patch(
            "api.routers.task2_newstore.get_prediction_service",
            side_effect=HTTPException(status_code=503, detail="init failed"),
        ), patch(
            "api.service_layer.task2_service._load_candidates_degraded",
            side_effect=RuntimeError("metadata missing"),
        ):
            resp = self.client.get("/api/v1/newstore/candidate-stores/駅前?limit=3")
            self.assertEqual(resp.status_code, 503)
            self.assertIn("init failed", resp.text)


if __name__ == "__main__":
    unittest.main()
