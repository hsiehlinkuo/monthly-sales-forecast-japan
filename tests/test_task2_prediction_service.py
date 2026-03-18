import unittest
from unittest.mock import patch
import os

import numpy as np

from task2_newstore_prediction.models.store import SimilarStore
from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


class _FakeLoop:
    async def run_in_executor(self, _executor, fn, *args):
        return fn(*args)


class _FakeSatelliteService:
    def download_satellite_image(self, _lat, _lon, store_id):
        return f"/tmp/{store_id}.jpg"


class _FakeClipService:
    def get_image_embedding(self, _path):
        return np.zeros(512, dtype=float)


class _FailingClipService:
    def get_image_embedding(self, _path):
        raise RuntimeError("clip crashed")


class _FakeFaissService:
    def __init__(self, stores):
        self._stores = stores

    def search_similar_stores(self, _full_vector, _store_location, _k, _request_data):
        return self._stores


class _FakeLlmService:
    model = "test-model"
    parallelism = 2

    def predict_sales(
        self,
        _satellite_image_path,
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
        svc.clip_service = _FakeClipService()
        similar_store = SimilarStore(
            store_id="S1",
            store_name="店铺1",
            similarity_score=0.95,
            avg_sales=1000000.0,
            satellite_image_path="/tmp/s1.jpg",
        )
        svc.faiss_service = _FakeFaissService([similar_store])
        svc.llm_service = _FakeLlmService()
        svc.image_weight = 0.75
        svc.poi_weight = 1.35
        svc.attr_weight = 1.25
        svc.generate_store_id = lambda: "NS_TEST_001"
        saved_calls = []
        svc._save_prediction_result = lambda result, request_data, satellite_path: saved_calls.append(
            (result.new_store_id, request_data["lat"], satellite_path)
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
            "poi_counts": {
                "office": 25,
                "industrial_logistics": 8,
                "education_culture": 12,
                "tourism": 5,
                "retail_dining": 45,
            },
        }

        with patch("task2_newstore_prediction.services.prediction_service.asyncio.get_event_loop", return_value=_FakeLoop()):
            result = await svc.predict(request_data)

        self.assertEqual(result.new_store_id, "NS_TEST_001")
        self.assertEqual(result.top1_prediction, 1200000.0)
        self.assertEqual(result.top2_avg, 1200000.0)
        self.assertEqual(len(result.similar_stores), 1)
        self.assertEqual(result.similar_stores[0].predicted_sales, 1200000.0)
        self.assertEqual(saved_calls, [("NS_TEST_001", 35.6, "/tmp/NS_TEST_001.jpg")])
        metrics = svc.get_last_prediction_metrics()
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["status"], "succeeded")
        self.assertEqual(metrics["new_store_id"], "NS_TEST_001")
        self.assertIn("total_ms", metrics)
        self.assertIn("stage_ms", metrics)
        self.assertIn("download_satellite", metrics["stage_ms"])
        self.assertIn("image_embedding", metrics["stage_ms"])
        self.assertIn("faiss_search", metrics["stage_ms"])
        self.assertIn("llm_predict", metrics["stage_ms"])

    async def test_predict_raises_when_no_similar_stores(self):
        svc = NewStorePredictionService.__new__(NewStorePredictionService)
        svc.satellite_service = _FakeSatelliteService()
        svc.clip_service = _FakeClipService()
        svc.faiss_service = _FakeFaissService([])
        svc.llm_service = _FakeLlmService()
        svc.image_weight = 0.75
        svc.poi_weight = 1.35
        svc.attr_weight = 1.25
        svc.generate_store_id = lambda: "NS_TEST_002"
        svc._save_prediction_result = lambda *_args, **_kwargs: None

        request_data = {
            "lat": 35.6,
            "lon": 139.6,
            "store_location": "商店街",
            "poi_counts": {},
            "store_type": "Building",
            "complex_facilities": "Yes",
            "parking": "No",
            "storefront_area": 120,
            "rent": 400000,
            "population": 10000,
        }

        with patch("task2_newstore_prediction.services.prediction_service.asyncio.get_event_loop", return_value=_FakeLoop()):
            with self.assertRaises(ValueError):
                await svc.predict(request_data)
        metrics = svc.get_last_prediction_metrics()
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["status"], "failed")
        self.assertEqual(metrics["failed_stage"], "faiss_search")

    async def test_predict_fallbacks_to_zero_embedding_on_clip_failure(self):
        svc = NewStorePredictionService.__new__(NewStorePredictionService)
        svc.satellite_service = _FakeSatelliteService()
        svc.clip_service = _FailingClipService()
        similar_store = SimilarStore(
            store_id="S2",
            store_name="店铺2",
            similarity_score=0.9,
            avg_sales=900000.0,
            satellite_image_path="/tmp/s2.jpg",
        )
        svc.faiss_service = _FakeFaissService([similar_store])
        svc.llm_service = _FakeLlmService()
        svc.image_weight = 0.75
        svc.poi_weight = 1.35
        svc.attr_weight = 1.25
        svc.generate_store_id = lambda: "NS_TEST_003"
        svc._save_prediction_result = lambda *_args, **_kwargs: None

        request_data = {
            "lat": 35.6,
            "lon": 139.6,
            "store_location": "商店街",
            "poi_counts": {},
            "store_type": "Building",
            "complex_facilities": "Yes",
            "parking": "No",
            "storefront_area": 120,
            "rent": 400000,
            "population": 10000,
        }

        with patch.dict(os.environ, {"TASK2_IMAGE_EMBED_FALLBACK_POLICY": "zero"}, clear=False):
            with patch("task2_newstore_prediction.services.prediction_service.asyncio.get_event_loop", return_value=_FakeLoop()):
                result = await svc.predict(request_data)

        self.assertEqual(result.new_store_id, "NS_TEST_003")
        self.assertEqual(result.top1_prediction, 1200000.0)
        metrics = svc.get_last_prediction_metrics()
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["status"], "succeeded")

    async def test_predict_raises_on_clip_failure_when_policy_is_raise(self):
        svc = NewStorePredictionService.__new__(NewStorePredictionService)
        svc.satellite_service = _FakeSatelliteService()
        svc.clip_service = _FailingClipService()
        svc.faiss_service = _FakeFaissService([])
        svc.llm_service = _FakeLlmService()
        svc.image_weight = 0.75
        svc.poi_weight = 1.35
        svc.attr_weight = 1.25
        svc.generate_store_id = lambda: "NS_TEST_004"
        svc._save_prediction_result = lambda *_args, **_kwargs: None

        request_data = {
            "lat": 35.6,
            "lon": 139.6,
            "store_location": "商店街",
            "poi_counts": {},
            "store_type": "Building",
            "complex_facilities": "Yes",
            "parking": "No",
            "storefront_area": 120,
            "rent": 400000,
            "population": 10000,
        }

        with patch.dict(os.environ, {"TASK2_IMAGE_EMBED_FALLBACK_POLICY": "raise"}, clear=False):
            with patch("task2_newstore_prediction.services.prediction_service.asyncio.get_event_loop", return_value=_FakeLoop()):
                with self.assertRaises(RuntimeError):
                    await svc.predict(request_data)

        metrics = svc.get_last_prediction_metrics()
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["status"], "failed")
        self.assertEqual(metrics["failed_stage"], "image_embedding")


if __name__ == "__main__":
    unittest.main()
