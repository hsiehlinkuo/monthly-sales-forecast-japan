import json
import tempfile
import unittest
from pathlib import Path

from task2_newstore_prediction.models.store import PredictionResult, SimilarStore
from task2_newstore_prediction.services.prediction_components.result_persistence import (
    build_prediction_result_payload,
    save_prediction_result,
)


def _sample_result() -> PredictionResult:
    return PredictionResult(
        new_store_id="NS_TEST_1",
        top1_prediction=1000,
        top2_avg=1100,
        top3_avg=1200,
        top4_avg=1300,
        top5_avg=1400,
        similar_stores=[
            SimilarStore(
                store_id="s1",
                store_name="Store 1",
                similarity_score=0.9,
                avg_sales=900,
                satellite_image_path="img1.png",
            )
        ],
        reasoning="ok",
    )


class Task2ResultPersistenceTests(unittest.TestCase):
    def test_build_payload_shape(self):
        result = _sample_result()
        payload = build_prediction_result_payload(
            result,
            {
                "lat": 35.0,
                "lon": 139.0,
                "population": 1000,
                "store_location": "駅前",
                "store_type": "Building",
                "complex_facilities": "Yes",
                "parking": "No",
                "storefront_area": 50,
                "rent": 200000,
                "poi_counts": {},
            },
            "sat.png",
        )
        self.assertIn("prediction_info", payload)
        self.assertIn("input_data", payload)
        self.assertIn("prediction_results", payload)
        self.assertIn("similar_stores", payload)
        self.assertEqual(payload["prediction_info"]["store_id"], "NS_TEST_1")

    def test_save_prediction_result(self):
        result = _sample_result()
        with tempfile.TemporaryDirectory() as td:
            output = save_prediction_result(
                result,
                {"lat": 1, "lon": 2, "poi_counts": {}},
                "sat.png",
                results_dir=Path(td),
            )
            self.assertTrue(output.exists())
            with open(output, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["prediction_info"]["store_id"], "NS_TEST_1")


if __name__ == "__main__":
    unittest.main()

