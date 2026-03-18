import json
import os
import tempfile
import unittest
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from api.models import NewStoreRequest
from api.service_layer import task2_service


class _FakeFaissService:
    def __init__(self, rows=None):
        self._rows = rows or []

    def get_candidate_stores(self, store_location: str, limit: int = 200):
        return self._rows[:limit]


class _FakePredictionService:
    def __init__(self, similar_stores=None, faiss_rows=None):
        self.faiss_service = _FakeFaissService(faiss_rows)
        self._similar_stores = similar_stores or []

    async def predict(self, _backend_data):
        return SimpleNamespace(
            similar_stores=self._similar_stores,
            top1_prediction=123.0,
            top2_avg=120.0,
            top3_avg=118.0,
            top4_avg=116.0,
            top5_avg=115.0,
        )


class _SlowPredictionService:
    def __init__(self, faiss_rows=None):
        self.faiss_service = _FakeFaissService(faiss_rows)

    async def predict(self, _backend_data):
        await asyncio.sleep(0.2)
        return SimpleNamespace(
            similar_stores=[],
            top1_prediction=0.0,
            top2_avg=0.0,
            top3_avg=0.0,
            top4_avg=0.0,
            top5_avg=0.0,
        )


class Task2ServiceLayerTests(unittest.IsolatedAsyncioTestCase):
    def _reset_warmup_state(self):
        task2_service._warmup_state = "idle"
        task2_service._warmup_error = None
        task2_service._warmup_started_at = None
        task2_service._warmup_finished_at = None
        task2_service._warmup_attempts = 0

    def test_build_prediction_service_kwargs_requires_env(self):
        required = [
            "MAPBOX_TOKEN",
            "OPENAI_API_KEY",
            "OPENAI_BASE_URL",
            "OPENAI_MODEL",
        ]
        for missing in required:
            with self.subTest(missing=missing):
                env = {
                    "MAPBOX_TOKEN": "x-mapbox",
                    "OPENAI_API_KEY": "x-key",
                    "OPENAI_BASE_URL": "https://example.com/v1",
                    "OPENAI_MODEL": "gpt-test",
                }
                env.pop(missing)
                with patch.dict(os.environ, env, clear=True):
                    with self.assertRaises(ValueError) as ctx:
                        task2_service._build_prediction_service_kwargs()
                self.assertIn(f"{missing} 环境变量未设置", str(ctx.exception))

    def test_build_prediction_service_kwargs_with_defaults_and_overrides(self):
        env = {
            "MAPBOX_TOKEN": "x-mapbox",
            "OPENAI_API_KEY": "x-key",
            "OPENAI_BASE_URL": "https://example.com/v1",
            "OPENAI_MODEL": "gpt-test",
            "FAISS_INDEX_PATH": "/tmp/custom.faiss",
            "METADATA_PATH": "/tmp/custom.csv",
        }
        with patch.dict(os.environ, env, clear=True):
            kwargs = task2_service._build_prediction_service_kwargs()
        self.assertEqual(kwargs["mapbox_token"], "x-mapbox")
        self.assertEqual(kwargs["openai_api_key"], "x-key")
        self.assertEqual(kwargs["openai_base_url"], "https://example.com/v1")
        self.assertEqual(kwargs["openai_model"], "gpt-test")
        self.assertEqual(kwargs["faiss_index_path"], "/tmp/custom.faiss")
        self.assertEqual(kwargs["metadata_path"], "/tmp/custom.csv")

        env.pop("FAISS_INDEX_PATH")
        env.pop("METADATA_PATH")
        with patch.dict(os.environ, env, clear=True):
            kwargs2 = task2_service._build_prediction_service_kwargs()
        self.assertEqual(kwargs2["faiss_index_path"], "vector_db/faiss_index.faiss")
        self.assertEqual(kwargs2["metadata_path"], "vector_db/store_metadata.csv")

    def test_load_candidates_degraded_reuses_cached_service(self):
        class _FakeFaissCtorService:
            created = 0

            def __init__(self, index_path, metadata_path):  # noqa: ARG002
                _FakeFaissCtorService.created += 1

            def get_candidate_stores(self, store_location: str, limit: int = 200):
                return [{"store_location": store_location, "limit": limit}]

        task2_service._degraded_faiss_service = None
        try:
            with patch(
                "task2_newstore_prediction.services.faiss_service.FAISSVectorService",
                _FakeFaissCtorService,
            ):
                rows1 = task2_service._load_candidates_degraded("駅前", 3)
                rows2 = task2_service._load_candidates_degraded("商店街", 5)
            self.assertEqual(_FakeFaissCtorService.created, 1)
            self.assertEqual(rows1[0]["store_location"], "駅前")
            self.assertEqual(rows2[0]["store_location"], "商店街")
        finally:
            task2_service._degraded_faiss_service = None

    async def test_predict_new_store_api_success(self):
        req = NewStoreRequest(
            latitude=35.0,
            longitude=139.0,
            characteristics={
                "population": 1000,
                "storeLocation": "商业",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "有",
                "storefrontArea": 100,
                "rent": 200000,
            },
            poiCounts={},
        )
        similar_store = SimpleNamespace(
            store_id="S1",
            store_name="店1",
            latitude=35.1,
            longitude=139.1,
        )
        service = _FakePredictionService(similar_stores=[similar_store])

        resp = await task2_service.predict_new_store_api(req, get_service=lambda: service)
        self.assertEqual(resp.top1_prediction, 123.0)
        self.assertEqual(len(resp.similar_stores), 1)
        self.assertEqual(resp.similar_stores[0].store_id, "S1")

    async def test_predict_new_store_api_uses_mock_fallback(self):
        req = NewStoreRequest(
            latitude=35.0,
            longitude=139.0,
            characteristics={
                "population": 1000,
                "storeLocation": "商业",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "有",
                "storefrontArea": 100,
                "rent": 200000,
            },
            poiCounts={},
        )

        def _raise_503():
            raise HTTPException(status_code=503, detail="init failed")

        with patch.dict(os.environ, {"NEWSTORE_ALLOW_MOCK_FALLBACK": "true"}):
            resp = await task2_service.predict_new_store_api(req, get_service=_raise_503)
        self.assertGreater(resp.top1_prediction, 0)
        self.assertGreaterEqual(len(resp.similar_stores), 1)

    async def test_predict_new_store_api_force_mock_predict(self):
        req = NewStoreRequest(
            latitude=35.0,
            longitude=139.0,
            characteristics={
                "population": 1000,
                "storeLocation": "商业",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "有",
                "storefrontArea": 100,
                "rent": 200000,
            },
            poiCounts={},
        )

        def _should_not_call():
            raise AssertionError("get_service should not be called when force mock is enabled")

        with patch.dict(os.environ, {"NEWSTORE_FORCE_MOCK_PREDICT": "true"}):
            resp = await task2_service.predict_new_store_api(req, get_service=_should_not_call)

        self.assertGreater(resp.top1_prediction, 0)
        self.assertGreaterEqual(len(resp.similar_stores), 1)

    async def test_predict_new_store_api_timeout_uses_quick_fallback(self):
        req = NewStoreRequest(
            latitude=35.0,
            longitude=139.0,
            characteristics={
                "population": 1000,
                "storeLocation": "商业",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "有",
                "storefrontArea": 100,
                "rent": 200000,
            },
            poiCounts={},
        )
        slow_service = _SlowPredictionService(
            faiss_rows=[
                {
                    "store_id": "A1",
                    "store_name": "候選A1",
                    "avg_sales": 1000.0,
                    "latitude": 35.1,
                    "longitude": 139.1,
                },
                {
                    "store_id": "A2",
                    "store_name": "候選A2",
                    "avg_sales": 900.0,
                    "latitude": 35.2,
                    "longitude": 139.2,
                },
            ]
        )

        with patch.dict(os.environ, {"NEWSTORE_PREDICT_TIMEOUT_SEC": "0.01"}, clear=False):
            resp = await task2_service.predict_new_store_api(req, get_service=lambda: slow_service)

        self.assertEqual(resp.top1_prediction, 1000.0)
        self.assertEqual(resp.top2_avg, 950.0)
        self.assertEqual(resp.top3_avg, 950.0)
        self.assertEqual(resp.similar_stores[0].store_id, "A1")
        self.assertEqual(resp.similar_stores[0].avg_sales, 1000.0)

    def test_get_candidate_stores_payload_degraded(self):
        def _raise_503():
            raise HTTPException(status_code=503, detail="init failed")

        with patch.object(
            task2_service,
            "_load_candidates_degraded",
            return_value=[{"store_id": "s1"}],
        ):
            payload = task2_service.get_candidate_stores_payload(
                store_location="商业",
                limit=5,
                get_service=_raise_503,
            )
        self.assertTrue(payload["degraded_mode"])
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["store_location"], "商店街")

    def test_get_candidate_stores_payload_lightweight_probe_short_circuit(self):
        original_service = task2_service._prediction_service
        task2_service._prediction_service = None
        try:
            with patch.object(
                task2_service,
                "_load_candidates_degraded",
                return_value=[{"store_id": "s1"}],
            ):
                payload = task2_service.get_candidate_stores_payload(
                    store_location="商业",
                    limit=5,
                    get_service=lambda: (_ for _ in ()).throw(
                        AssertionError("get_service should not be called")
                    ),
                    use_lightweight_probe=True,
                )
        finally:
            task2_service._prediction_service = original_service

        self.assertTrue(payload["degraded_mode"])
        self.assertEqual(payload["mode"], "lightweight_probe")
        self.assertFalse(payload["service_initialized"])
        self.assertEqual(payload["count"], 1)

    def test_get_candidate_stores_payload_lightweight_probe_fallback_to_service_path(self):
        original_service = task2_service._prediction_service
        task2_service._prediction_service = None
        fake_service = _FakePredictionService(
            faiss_rows=[
                {"store_id": "s1", "store_location": "商店街"},
                {"store_id": "s2", "store_location": "商店街"},
            ]
        )
        try:
            with patch.object(
                task2_service,
                "_load_candidates_degraded",
                side_effect=RuntimeError("degraded unavailable"),
            ):
                payload = task2_service.get_candidate_stores_payload(
                    store_location="商业",
                    limit=1,
                    get_service=lambda: fake_service,
                    use_lightweight_probe=True,
                )
        finally:
            task2_service._prediction_service = original_service

        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["store_location"], "商店街")
        self.assertNotIn("mode", payload)

    def test_get_candidate_stores_payload_rethrows_503_when_degraded_fails(self):
        def _raise_503():
            raise HTTPException(status_code=503, detail="init failed")

        with patch.object(
            task2_service,
            "_load_candidates_degraded",
            side_effect=RuntimeError("metadata missing"),
        ):
            with self.assertRaises(HTTPException) as ctx:
                task2_service.get_candidate_stores_payload(
                    store_location="商业",
                    limit=5,
                    get_service=_raise_503,
                )
        self.assertEqual(ctx.exception.status_code, 503)

    def test_prediction_result_and_list_payload(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            sample = {
                "prediction_info": {"store_id": "NS_1", "prediction_time": "2026-01-01T00:00:00"},
                "prediction_results": {"top1_prediction": "999.0"},
                "input_data": {
                    "location": {"lat": 35.0, "lon": 139.0},
                    "characteristics": {"store_location": "駅前"},
                },
            }
            with open(root / "NS_1.json", "w", encoding="utf-8") as f:
                json.dump(sample, f, ensure_ascii=False)

            with patch.object(task2_service, "TASK2_PREDICTIONS_ROOT", root):
                detail = task2_service.get_prediction_result_payload("NS_1")
                self.assertEqual(detail["prediction_results"]["top1_prediction"], "999.0")

                listing = task2_service.list_prediction_results_payload(limit=10, offset=0)
                self.assertEqual(listing["total"], 1)
                self.assertEqual(listing["predictions"][0]["store_id"], "NS_1")
                self.assertEqual(listing["predictions"][0]["top1_prediction"], 999.0)
                self.assertEqual(listing["predictions"][0]["location"]["latitude"], 35.0)
                self.assertEqual(listing["predictions"][0]["location"]["longitude"], 139.0)

    def test_health_payload(self):
        self._reset_warmup_state()
        healthy_service = SimpleNamespace(
            faiss_service=SimpleNamespace(index=SimpleNamespace(ntotal=10)),
            get_last_prediction_metrics=lambda: {"status": "succeeded", "total_ms": 321},
        )
        original_service = task2_service._prediction_service
        task2_service._prediction_service = healthy_service
        try:
            code, payload = task2_service.get_task2_health_payload(
                get_service=lambda: healthy_service
            )
        finally:
            task2_service._prediction_service = original_service
        self.assertEqual(code, 200)
        self.assertTrue(payload["faiss_loaded"])
        self.assertEqual(payload["faiss_index_size"], 10)
        self.assertIn("warmup", payload)
        self.assertIn("latest_prediction_metrics", payload)
        self.assertEqual(payload["latest_prediction_metrics"]["total_ms"], 321)

        def _raise_503():
            raise HTTPException(status_code=503, detail="init failed")

        code2, payload2 = task2_service.get_task2_health_payload(
            get_service=_raise_503
        )
        self.assertEqual(code2, 503)
        self.assertEqual(payload2["status"], "unhealthy")
        self.assertIn("warmup", payload2)
        self.assertIn("latest_prediction_metrics", payload2)

    def test_start_task2_warmup_sync_success(self):
        self._reset_warmup_state()
        with patch(
            "api.service_layer.task2_service.get_prediction_service",
            return_value=object(),
        ) as mock_get:
            started = task2_service.start_task2_warmup(force=False, background=False)
        self.assertTrue(started)
        mock_get.assert_called_once()

        status = task2_service.get_task2_warmup_status()
        self.assertEqual(status["state"], "succeeded")
        self.assertEqual(status["attempts"], 1)
        self.assertIsNone(status["error"])
        self.assertIsNotNone(status["started_at"])
        self.assertIsNotNone(status["finished_at"])

    def test_start_task2_warmup_skips_when_running(self):
        self._reset_warmup_state()
        task2_service._warmup_state = "running"
        started = task2_service.start_task2_warmup(force=False, background=False)
        self.assertFalse(started)

    def test_health_payload_lightweight_probe_when_service_uninitialized(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            faiss_path = Path(tmpdir) / "faiss_index.faiss"
            metadata_path = Path(tmpdir) / "store_metadata.csv"
            faiss_path.write_bytes(b"")
            metadata_path.write_text("store_id\n", encoding="utf-8")

            env = {
                "MAPBOX_TOKEN": "x-mapbox",
                "OPENAI_API_KEY": "x-key",
                "OPENAI_BASE_URL": "https://example.com/v1",
                "OPENAI_MODEL": "gpt-test",
                "FAISS_INDEX_PATH": str(faiss_path),
                "METADATA_PATH": str(metadata_path),
            }
            original_service = task2_service._prediction_service
            task2_service._prediction_service = None
            try:
                with patch.dict(os.environ, env, clear=True):
                    code, payload = task2_service.get_task2_health_payload(
                        use_lightweight_probe=True
                    )
            finally:
                task2_service._prediction_service = original_service

        self.assertEqual(code, 200)
        self.assertEqual(payload["status"], "healthy")
        self.assertEqual(payload["mode"], "lightweight_probe")
        self.assertFalse(payload["service_initialized"])

    def test_health_payload_lightweight_probe_missing_files(self):
        missing_faiss = "/tmp/not-exist.faiss"
        missing_meta = "/tmp/not-exist.csv"
        env = {
            "MAPBOX_TOKEN": "x-mapbox",
            "OPENAI_API_KEY": "x-key",
            "OPENAI_BASE_URL": "https://example.com/v1",
            "OPENAI_MODEL": "gpt-test",
            "FAISS_INDEX_PATH": missing_faiss,
            "METADATA_PATH": missing_meta,
        }
        original_service = task2_service._prediction_service
        task2_service._prediction_service = None
        try:
            with patch.dict(os.environ, env, clear=True):
                code, payload = task2_service.get_task2_health_payload(
                    use_lightweight_probe=True
                )
        finally:
            task2_service._prediction_service = original_service

        self.assertEqual(code, 503)
        self.assertEqual(payload["status"], "unhealthy")
        self.assertFalse(payload["service_initialized"])
        self.assertIn(missing_faiss, payload["missing_files"])
        self.assertIn(missing_meta, payload["missing_files"])


if __name__ == "__main__":
    unittest.main()
