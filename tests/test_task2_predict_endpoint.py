import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from api.main import app


class _CapturePredictService:
    def __init__(self):
        self.received = None

    async def predict(self, backend_data):
        self.received = backend_data
        return SimpleNamespace(
            new_store_id="NS_CREATED_1",
            prediction_time="2026-01-01T00:00:00",
            similar_stores=[
                SimpleNamespace(
                    store_id="330155",
                    store_name="蒲田店",
                    latitude=35.556538,
                    longitude=139.651388,
                    avg_sales=6900000.0,
                    predicted_sales=7000000.0,
                )
            ],
            top1_prediction=7000000.0,
            top2_avg=6800000.0,
            top3_avg=6700000.0,
            top4_avg=6600000.0,
            top5_avg=6500000.0,
            reasoning="full reasoning text",
        )


class _FailPredictService:
    async def predict(self, _backend_data):
        raise RuntimeError("predict crashed")


class Task2PredictEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_predict_endpoint_maps_frontend_payload_correctly(self):
        fake_service = _CapturePredictService()
        request_json = {
            "latitude": 35.6762,
            "longitude": 139.6503,
            "characteristics": {
                "population": 50000,
                "storeLocation": "商业",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "无",
                "storefrontArea": 150,
                "rent": 500000,
            },
            "poiCounts": {
                "office": 25,
                "industrialLogistics": 8,
                "educationCulture": 12,
                "tourism": 5,
                "retailDining": 45,
            },
        }

        with patch("api.routers.task2_newstore.get_prediction_service", return_value=fake_service):
            resp = self.client.post("/api/v1/newstore/predict", json=request_json)

        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(payload["storeId"], "NS_CREATED_1")
        self.assertEqual(payload["storeName"], "NS_CREATED_1")
        self.assertEqual(payload["generatedAt"], "2026-01-01T00:00:00")
        self.assertEqual(payload["predictionTime"], "2026-01-01T00:00:00")
        self.assertEqual(payload["finalPredictionSales"], 6800000.0)
        self.assertEqual(payload["errorMetrics"]["wmape"], 0.0)
        self.assertEqual(payload["monthlyData"][0]["month"], "FINAL")
        self.assertEqual(payload["monthlyData"][0]["predictionSales"], 6800000.0)
        self.assertEqual(payload["predictionSummary"]["top1Prediction"], 7000000.0)
        self.assertEqual(payload["characteristics"]["storeLocation"], "商店街")
        self.assertEqual(payload["characteristics"]["storeType"], "Building")
        self.assertEqual(payload["poiCounts"]["office"], 25.0)
        self.assertEqual(payload["location"]["latitude"], 35.6762)
        self.assertEqual(payload["location"]["longitude"], 139.6503)
        self.assertEqual(payload["similarStores"][0]["storeId"], "330155")
        self.assertEqual(payload["similarStores"][0]["avgSales"], 6900000.0)
        self.assertEqual(payload["similarStores"][0]["predictedSales"], 7000000.0)
        self.assertEqual(payload["store_id"], "NS_CREATED_1")
        self.assertEqual(payload["prediction_time"], "2026-01-01T00:00:00")
        self.assertEqual(payload["reasoning"], "full reasoning text")
        self.assertEqual(payload["top1_prediction"], 7000000.0)
        self.assertEqual(payload["top2_avg"], 6800000.0)
        self.assertEqual(payload["top3_avg"], 6700000.0)
        self.assertEqual(payload["similar_stores"][0]["store_id"], "330155")
        self.assertEqual(payload["similar_stores"][0]["avg_sales"], 6900000.0)
        self.assertEqual(payload["similar_stores"][0]["predicted_sales"], 7000000.0)

        mapped = fake_service.received
        self.assertIsNotNone(mapped)
        self.assertEqual(mapped["lat"], 35.6762)
        self.assertEqual(mapped["lon"], 139.6503)
        self.assertEqual(mapped["store_location"], "商店街")
        self.assertEqual(mapped["store_type"], "Building")
        self.assertEqual(mapped["complex_facilities"], "Yes")
        self.assertEqual(mapped["parking"], "No")
        self.assertEqual(mapped["population"], 50000)
        self.assertEqual(mapped["poi_counts"]["office"], 25)
        self.assertEqual(mapped["poi_counts"]["industrial_logistics"], 8)
        self.assertEqual(mapped["poi_counts"]["education_culture"], 12)
        self.assertEqual(mapped["poi_counts"]["retail_dining"], 45)
        self.assertEqual(mapped["poi_counts"]["tourism"], 5)

    def test_predict_endpoint_returns_503_when_service_init_fails(self):
        with patch("api.routers.task2_newstore.get_prediction_service") as mock_get:
            mock_get.side_effect = HTTPException(status_code=503, detail="init failed")
            resp = self.client.post(
                "/api/v1/newstore/predict",
                json={
                    "latitude": 35.0,
                    "longitude": 139.0,
                    "characteristics": {
                        "population": 1000,
                        "storeLocation": "住宅",
                        "storeType": "1",
                        "complexFacilities": "有",
                        "parkingAvailable": "有",
                        "storefrontArea": 80,
                        "rent": 200000,
                    },
                },
            )

        self.assertEqual(resp.status_code, 503)
        self.assertIn("init failed", resp.text)

    def test_predict_endpoint_returns_500_when_predict_raises_non_http_exception(self):
        with patch("api.routers.task2_newstore.get_prediction_service", return_value=_FailPredictService()):
            resp = self.client.post(
                "/api/v1/newstore/predict",
                json={
                    "latitude": 35.0,
                    "longitude": 139.0,
                    "characteristics": {
                        "population": 1000,
                        "storeLocation": "住宅",
                        "storeType": "1",
                        "complexFacilities": "有",
                        "parkingAvailable": "有",
                        "storefrontArea": 80,
                        "rent": 200000,
                    },
                },
            )

        self.assertEqual(resp.status_code, 500)
        self.assertIn("任务2预测失败", resp.text)

    def test_predict_endpoint_422_when_population_is_non_positive(self):
        resp = self.client.post(
            "/api/v1/newstore/predict",
            json={
                "latitude": 35.0,
                "longitude": 139.0,
                "characteristics": {
                    "population": 0,
                    "storeLocation": "住宅",
                    "storeType": "1",
                    "complexFacilities": "有",
                    "parkingAvailable": "有",
                    "storefrontArea": 80,
                    "rent": 200000,
                },
            },
        )

        self.assertEqual(resp.status_code, 422)

    def test_predict_endpoint_422_when_latitude_out_of_range(self):
        resp = self.client.post(
            "/api/v1/newstore/predict",
            json={
                "latitude": 123.45,
                "longitude": 139.0,
                "characteristics": {
                    "population": 1000,
                    "storeLocation": "住宅",
                    "storeType": "1",
                    "complexFacilities": "有",
                    "parkingAvailable": "有",
                    "storefrontArea": 80,
                    "rent": 200000,
                },
            },
        )

        self.assertEqual(resp.status_code, 422)

    def test_predict_endpoint_422_when_poi_counts_negative(self):
        resp = self.client.post(
            "/api/v1/newstore/predict",
            json={
                "latitude": 35.0,
                "longitude": 139.0,
                "characteristics": {
                    "population": 1000,
                    "storeLocation": "住宅",
                    "storeType": "1",
                    "complexFacilities": "有",
                    "parkingAvailable": "有",
                    "storefrontArea": 80,
                    "rent": 200000,
                },
                "poiCounts": {
                    "office": -1,
                },
            },
        )

        self.assertEqual(resp.status_code, 422)

    def test_predict_endpoint_422_when_store_location_is_unknown(self):
        resp = self.client.post(
            "/api/v1/newstore/predict",
            json={
                "latitude": 35.0,
                "longitude": 139.0,
                "characteristics": {
                    "population": 1000,
                    "storeLocation": "9",
                    "storeType": "1",
                    "complexFacilities": "有",
                    "parkingAvailable": "有",
                    "storefrontArea": 80,
                    "rent": 200000,
                },
            },
        )

        self.assertEqual(resp.status_code, 422)

    def test_predict_endpoint_accepts_trimmed_text_and_numeric_store_type(self):
        fake_service = _CapturePredictService()
        request_json = {
            "latitude": 35.6762,
            "longitude": 139.6503,
            "characteristics": {
                "population": 50000,
                "storeLocation": " 商业 ",
                "storeType": 1,
                "complexFacilities": " 有 ",
                "parkingAvailable": " 无 ",
                "storefrontArea": 150,
                "rent": 500000,
            },
        }

        with patch("api.routers.task2_newstore.get_prediction_service", return_value=fake_service):
            resp = self.client.post("/api/v1/newstore/predict", json=request_json)

        self.assertEqual(resp.status_code, 200)
        mapped = fake_service.received
        self.assertEqual(mapped["store_location"], "商店街")
        self.assertEqual(mapped["store_type"], "Building")
        self.assertEqual(mapped["complex_facilities"], "Yes")
        self.assertEqual(mapped["parking"], "No")


if __name__ == "__main__":
    unittest.main()
