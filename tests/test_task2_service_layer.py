import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from api.schemas import NewStoreRequest
from api.service_layer import task2_service


class _FakePredictionService:
    def __init__(self, similar_stores=None):
        self._similar_stores = similar_stores or []

    async def predict(self, _backend_data):
        return SimpleNamespace(
            new_store_id="NS_TEST_1",
            prediction_time="2026-01-01T00:00:00",
            similar_stores=self._similar_stores,
            top1_prediction=123.0,
            top2_avg=120.0,
            top3_avg=118.0,
            top4_avg=116.0,
            top5_avg=115.0,
            reasoning="full reasoning",
        )


class _SlowPredictionService:
    async def predict(self, _backend_data):
        await asyncio.sleep(0.2)
        return SimpleNamespace(
            new_store_id="NS_SLOW",
            similar_stores=[],
            top1_prediction=0.0,
            top2_avg=0.0,
            top3_avg=0.0,
            top4_avg=0.0,
            top5_avg=0.0,
            reasoning="",
        )


class Task2ServiceLayerTests(unittest.IsolatedAsyncioTestCase):
    def _build_request(self) -> NewStoreRequest:
        return NewStoreRequest(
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

    def test_build_prediction_service_kwargs_requires_env(self):
        required = [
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
            "METADATA_PATH": "/tmp/custom.csv",
            "TASK2_RF_SOURCE_CSV": "/tmp/source.csv",
            "TASK2_RF_IMAGE_DIR": "/tmp/map",
        }
        with patch.dict(os.environ, env, clear=True):
            kwargs = task2_service._build_prediction_service_kwargs()
        self.assertEqual(kwargs["mapbox_token"], "x-mapbox")
        self.assertEqual(kwargs["openai_api_key"], "x-key")
        self.assertEqual(kwargs["openai_base_url"], "https://example.com/v1")
        self.assertEqual(kwargs["openai_model"], "gpt-test")
        self.assertEqual(kwargs["metadata_path"], "/tmp/custom.csv")
        self.assertEqual(kwargs["source_csv_path"], "/tmp/source.csv")
        self.assertEqual(kwargs["image_dir"], "/tmp/map")

    async def test_predict_new_store_api_success(self):
        similar_store = SimpleNamespace(
            store_id="S1",
            store_name="店1",
            latitude=35.1,
            longitude=139.1,
            avg_sales=900.0,
            predicted_sales=950.0,
        )
        service = _FakePredictionService(similar_stores=[similar_store])

        resp = await task2_service.predict_new_store_api(self._build_request(), get_service=lambda: service)
        self.assertEqual(resp.storeId, "NS_TEST_1")
        self.assertEqual(resp.storeName, "NS_TEST_1")
        self.assertEqual(resp.generatedAt, "2026-01-01T00:00:00")
        self.assertEqual(resp.predictionTime, "2026-01-01T00:00:00")
        self.assertEqual(resp.finalPredictionSales, 120.0)
        self.assertEqual(resp.monthlyData[0].month, "FINAL")
        self.assertEqual(resp.monthlyData[0].predictionSales, 120.0)
        self.assertEqual(resp.characteristics["storeLocation"], "商店街")
        self.assertEqual(resp.poiCounts["office"], 0.0)
        self.assertEqual(resp.location["latitude"], 35.0)
        self.assertEqual(resp.similarStores[0]["storeId"], "S1")
        self.assertEqual(resp.store_id, "NS_TEST_1")
        self.assertEqual(resp.prediction_time, "2026-01-01T00:00:00")
        self.assertEqual(resp.reasoning, "full reasoning")
        self.assertEqual(resp.top1_prediction, 123.0)
        self.assertEqual(len(resp.similar_stores), 1)
        self.assertEqual(resp.similar_stores[0].store_id, "S1")
        self.assertEqual(resp.similar_stores[0].prediction_sales, 950.0)

    async def test_predict_new_store_api_returns_503_when_service_init_fails(self):
        def _raise_503():
            raise HTTPException(status_code=503, detail="init failed")

        with self.assertRaises(HTTPException) as ctx:
            await task2_service.predict_new_store_api(self._build_request(), get_service=_raise_503)
        self.assertEqual(ctx.exception.status_code, 503)
        self.assertIn("init failed", str(ctx.exception.detail))

    async def test_predict_new_store_api_returns_504_when_prediction_times_out(self):
        with patch.dict(os.environ, {"NEWSTORE_PREDICT_TIMEOUT_SEC": "0.01"}, clear=False):
            with self.assertRaises(HTTPException) as ctx:
                await task2_service.predict_new_store_api(
                    self._build_request(),
                    get_service=lambda: _SlowPredictionService(),
                )
        self.assertEqual(ctx.exception.status_code, 504)
        self.assertIn("任务2预测超时", str(ctx.exception.detail))

    def test_prediction_result_and_list_payload(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            sample = {
                "prediction_info": {"store_id": "NS_1", "prediction_time": "2026-01-01T00:00:00"},
                "prediction_results": {
                    "top1_prediction": "999.0",
                    "top2_avg": "888.0",
                    "top3_avg": "777.0",
                    "top4_avg": "666.0",
                    "top5_avg": "555.0",
                },
                "input_data": {
                    "location": {"lat": 35.0, "lon": 139.0},
                    "characteristics": {"store_location": "駅前"},
                },
                "similar_stores": [
                    {
                        "store_id": "s1",
                        "store_name": "Store 1",
                        "actual_avg_sales": 900.0,
                        "predicted_sales": 950.0,
                    }
                ],
                "reasoning": "full reasoning text",
            }
            with open(root / "NS_1.json", "w", encoding="utf-8") as f:
                json.dump(sample, f, ensure_ascii=False)

            with patch.object(task2_service, "TASK2_PREDICTIONS_ROOT", root):
                detail = task2_service.get_prediction_result_payload("NS_1")
                self.assertEqual(detail["prediction_results"]["top1_prediction"], "999.0")
                self.assertEqual(detail["storeId"], "NS_1")
                self.assertEqual(detail["storeName"], "NS_1")
                self.assertEqual(detail["generatedAt"], "2026-01-01T00:00:00")
                self.assertEqual(detail["finalPredictionSales"], 888.0)
                self.assertEqual(detail["monthlyData"][0]["predictionSales"], 888.0)
                self.assertEqual(detail["location"]["latitude"], 35.0)
                self.assertEqual(detail["characteristics"]["storeLocation"], "駅前")
                self.assertEqual(detail["store_id"], "NS_1")
                self.assertEqual(detail["top1_prediction"], 999.0)
                self.assertEqual(detail["top2_avg"], 888.0)
                self.assertEqual(detail["similar_stores"][0]["baseline"], 900.0)

                listing = task2_service.list_prediction_results_payload(limit=10, offset=0)
                self.assertEqual(len(listing), 1)
                self.assertEqual(listing[0]["storeId"], "NS_1")
                self.assertEqual(listing[0]["storeName"], "NS_1")
                self.assertEqual(listing[0]["generatedAt"], "2026-01-01T00:00:00")
                self.assertEqual(listing[0]["top1Prediction"], 999.0)
                self.assertEqual(listing[0]["latitude"], 35.0)
                self.assertEqual(listing[0]["longitude"], 139.0)
                self.assertEqual(listing[0]["reasoning"], "full reasoning text")

    def test_delete_prediction_result_payload(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            artifacts_dir = root / "artifacts" / "NS_1"
            artifacts_dir.mkdir(parents=True)
            satellite = root / "NS_1.png"
            target_json = artifacts_dir / "target_store_NS_1.json"
            similar_json = artifacts_dir / "similar_stores_NS_1.json"
            satellite.write_text("x", encoding="utf-8")
            target_json.write_text("{}", encoding="utf-8")
            similar_json.write_text("{}", encoding="utf-8")
            sample = {
                "prediction_info": {
                    "store_id": "NS_1",
                    "prediction_time": "2026-01-01T00:00:00",
                    "satellite_image": str(satellite),
                },
                "selection_artifacts": {
                    "target_store_json": str(target_json),
                    "similar_stores_json": str(similar_json),
                },
            }
            with open(root / "NS_1.json", "w", encoding="utf-8") as f:
                json.dump(sample, f, ensure_ascii=False)

            with patch.object(task2_service, "TASK2_PREDICTIONS_ROOT", root):
                payload = task2_service.delete_prediction_result_payload("NS_1")

            self.assertTrue(payload["deleted"])
            self.assertEqual(payload["store_id"], "NS_1")
            self.assertFalse((root / "NS_1.json").exists())
            self.assertFalse(artifacts_dir.exists())
            self.assertFalse(satellite.exists())


if __name__ == "__main__":
    unittest.main()
