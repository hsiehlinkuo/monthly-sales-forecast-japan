import os
import tempfile
import time
import unittest
from unittest.mock import patch

from task2_newstore_prediction.models.store import SimilarStore
from task2_newstore_prediction.services.llm_service import LLMPredictionService


def _make_store(store_id: str, store_name: str) -> SimilarStore:
    return SimilarStore(
        store_id=store_id,
        store_name=store_name,
        similarity_score=0.9,
        avg_sales=1000.0,
        satellite_image_path="/tmp/non-existent-reference.jpg",
    )


class Task2LLMServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = LLMPredictionService(
            api_key="test-key",
            base_url="http://localhost:8000/v1",
            model="test-model",
        )

    def test_try_encode_image_missing_file_returns_none(self):
        encoded = self.service._try_encode_image(
            "/tmp/definitely-not-found-image.jpg",
            "missing-image",
        )
        self.assertIsNone(encoded)

    def test_build_message_content_fallback_when_reference_missing(self):
        content = self.service._build_message_content(
            prompt="hello",
            reference_store_name="A店",
            reference_store_image_b64=None,
            new_store_image_b64="abc123",
        )
        image_items = [item for item in content if item.get("type") == "image_url"]
        self.assertEqual(len(image_items), 1)
        self.assertIn("abc123", image_items[0]["image_url"]["url"])
        fallback_texts = [
            item.get("text", "")
            for item in content
            if item.get("type") == "text"
        ]
        self.assertTrue(
            any(
                "Satellite evidence insufficient for reference store image."
                in text
                for text in fallback_texts
            )
        )

    def test_predict_sales_parallel_keeps_input_order(self):
        stores = [
            _make_store("S1", "店铺1"),
            _make_store("S2", "店铺2"),
            _make_store("S3", "店铺3"),
        ]

        with tempfile.NamedTemporaryFile(suffix=".jpg") as f:
            f.write(b"fake-image")
            f.flush()

            def _mock_predict(_new_img, _attrs, ref_store):
                if ref_store.store_id == "S1":
                    time.sleep(0.03)
                if ref_store.store_id == "S2":
                    time.sleep(0.01)
                return {
                    "reference_store": ref_store.store_name,
                    "reference_sales": ref_store.avg_sales,
                    "similarity_score": ref_store.similarity_score,
                    "prediction_text": "ok",
                }

            with patch.dict(os.environ, {"TASK2_LLM_PARALLELISM": "3"}):
                service = LLMPredictionService(
                    api_key="test-key",
                    base_url="http://localhost:8000/v1",
                    model="test-model",
                )
                with patch.object(service, "_predict_single_store", side_effect=_mock_predict):
                    result = service.predict_sales(
                        new_store_image=f.name,
                        new_store_attrs={},
                        similar_stores=stores,
                    )

        self.assertEqual(
            [item["reference_store"] for item in result["predictions"]],
            ["店铺1", "店铺2", "店铺3"],
        )

    def test_predict_sales_handles_single_store_failure(self):
        stores = [_make_store("S1", "店铺1"), _make_store("S2", "店铺2")]

        with tempfile.NamedTemporaryFile(suffix=".jpg") as f:
            f.write(b"fake-image")
            f.flush()

            def _mock_predict(_new_img, _attrs, ref_store):
                if ref_store.store_id == "S2":
                    raise RuntimeError("mock failed")
                return {
                    "reference_store": ref_store.store_name,
                    "reference_sales": ref_store.avg_sales,
                    "similarity_score": ref_store.similarity_score,
                    "prediction_text": "ok",
                }

            with patch.object(self.service, "_predict_single_store", side_effect=_mock_predict):
                result = self.service.predict_sales(
                    new_store_image=f.name,
                    new_store_attrs={},
                    similar_stores=stores,
                )

        self.assertEqual(len(result["predictions"]), 2)
        self.assertEqual(result["predictions"][0]["reference_store"], "店铺1")
        self.assertEqual(result["predictions"][1]["reference_store"], "店铺2")
        self.assertTrue(result["predictions"][1]["prediction_text"].startswith("Error:"))

    def test_predict_sales_empty_similar_stores_returns_directly(self):
        with patch.object(self.service, "_try_encode_image") as encode_mock:
            result = self.service.predict_sales(
                new_store_image="/tmp/any.jpg",
                new_store_attrs={},
                similar_stores=[],
            )

        self.assertEqual(result, {"predictions": [], "similar_stores": []})
        encode_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
