import unittest
from unittest.mock import patch

from task2_newstore_prediction.models.store import SimilarStore
from task2_newstore_prediction.services.faiss_service import SimilarStoreSelectionResult
from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


class _FakeLoop:
    async def run_in_executor(self, _executor, fn, *args):
        return fn(*args)


class _FakeSatelliteService:
    def download_satellite_image(self, _lat, _lon, store_id):
        return f"/tmp/{store_id}.png"


class _FakeSelectorService:
    def __init__(self, stores):
        self._stores = stores

    def prepare_query_store(self, request_data, store_id, image_path):
        return {
            "request_data": request_data,
            "store_id": store_id,
            "image_path": image_path,
        }

    def search_similar_stores(self, query_store, _store_location, _k, _request_data):
        if not self._stores:
            return SimilarStoreSelectionResult(
                similar_stores=[],
                target_prediction=0.0,
                target_json_path="",
                similar_json_path="",
            )
        return SimilarStoreSelectionResult(
            similar_stores=self._stores,
            target_prediction=1110000.0,
            target_json_path="/tmp/target_store.json",
            similar_json_path="/tmp/similar_stores.json",
        )


class _FakeLlmService:
    model = "test-model"
    parallelism = 2

    def predict_sales(
        self,
        _image_path,
        _request_data,
        similar_stores,
        _deadline_monotonic=None,
    ):
        return {
            "predictions": [
                {
                    "reference_store": similar_stores[0].store_name,
                    "reference_sales": similar_stores[0].avg_sales,
                    "similarity_score": similar_stores[0].similarity_score,
                    "prediction_text": (
                        '{"reasoning for the monthly average sales of the new store":["a"],'
                        '"predicted monthly average sales of the new store":1200000}'
                    ),
                }
            ],
            "similar_stores": similar_stores,
        }


class Task2PredictionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_predict_happy_path(self):
        svc = NewStorePredictionService.__new__(NewStorePredictionService)
        svc.satellite_service = _FakeSatelliteService()
        similar_store = SimilarStore(
            store_id="S1",
            store_name="店铺1",
            similarity_score=0.95,
            avg_sales=1000000.0,
            satellite_image_path="/tmp/s1.png",
            ml_reference_prediction=1110000.0,
        )
        svc.faiss_service = _FakeSelectorService([similar_store])
        svc.llm_service = _FakeLlmService()
        svc.generate_store_id = lambda: "NS_TEST_001"
        saved_calls = []
        svc._save_prediction_result = lambda result, request_data, image_path: saved_calls.append(
            (result.new_store_id, request_data["lat"], image_path)
        )

        request_data = {
            "lat": 35.6,
            "lon": 139.6,
            "population": 50000,
            "store_location": "商店街",
            "store_type": "Building",
            "complex_facilities": "Yes",
            "parking": "No",
            "storefront_area": 150,
            "rent": 500000,
            "poi_counts": {},
            "selection_inputs": {},
        }

        with patch("task2_newstore_prediction.services.prediction_service.asyncio.get_event_loop", return_value=_FakeLoop()):
            result = await svc.predict(request_data)

        self.assertEqual(result.new_store_id, "NS_TEST_001")
        self.assertEqual(result.top1_prediction, 1200000.0)
        self.assertEqual(result.top2_avg, 1200000.0)
        self.assertEqual(len(result.similar_stores), 1)
        self.assertEqual(result.similar_stores[0].predicted_sales, 1200000.0)
        self.assertEqual(result.selection_target_prediction, 1110000.0)
        self.assertEqual(result.selection_artifacts["target_store_json"], "/tmp/target_store.json")
        self.assertEqual(saved_calls, [("NS_TEST_001", 35.6, "/tmp/NS_TEST_001.png")])

        metrics = svc.get_last_prediction_metrics()
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["status"], "succeeded")
        self.assertEqual(metrics["new_store_id"], "NS_TEST_001")
        self.assertIn("download_satellite", metrics["stage_ms"])
        self.assertIn("image_embedding", metrics["stage_ms"])
        self.assertIn("faiss_search", metrics["stage_ms"])
        self.assertIn("llm_predict", metrics["stage_ms"])

    async def test_predict_raises_when_no_similar_stores(self):
        svc = NewStorePredictionService.__new__(NewStorePredictionService)
        svc.satellite_service = _FakeSatelliteService()
        svc.faiss_service = _FakeSelectorService([])
        svc.llm_service = _FakeLlmService()
        svc.generate_store_id = lambda: "NS_TEST_002"
        svc._save_prediction_result = lambda *_args, **_kwargs: None

        request_data = {
            "lat": 35.6,
            "lon": 139.6,
            "store_location": "商店街",
            "poi_counts": {},
            "selection_inputs": {},
        }

        with patch("task2_newstore_prediction.services.prediction_service.asyncio.get_event_loop", return_value=_FakeLoop()):
            with self.assertRaises(ValueError):
                await svc.predict(request_data)

        metrics = svc.get_last_prediction_metrics()
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["status"], "failed")
        self.assertEqual(metrics["failed_stage"], "faiss_search")


if __name__ == "__main__":
    unittest.main()
