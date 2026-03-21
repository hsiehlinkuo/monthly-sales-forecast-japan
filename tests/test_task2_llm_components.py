import unittest

from task2_newstore_prediction.models.store import SimilarStore
from task2_newstore_prediction.services.llm_components import (
    build_error_prediction,
    build_message_content,
    build_prediction_prompt,
    compute_max_workers,
)


class Task2LlmComponentsTests(unittest.TestCase):
    def test_compute_max_workers(self):
        self.assertEqual(compute_max_workers(0, 3), 1)
        self.assertEqual(compute_max_workers(2, 3), 2)
        self.assertEqual(compute_max_workers(5, 1), 1)
        self.assertEqual(compute_max_workers(5, 0), 1)

    def test_build_message_content_with_and_without_images(self):
        content = build_message_content(
            prompt="hello",
            reference_store_name="A店",
            reference_store_image_b64=None,
            new_store_image_b64="abc123",
        )
        image_items = [item for item in content if item.get("type") == "image_url"]
        self.assertEqual(len(image_items), 1)
        self.assertIn("abc123", image_items[0]["image_url"]["url"])
        text_blob = "\n".join(item.get("text", "") for item in content if item.get("type") == "text")
        self.assertIn("Satellite evidence insufficient for reference store image.", text_blob)
        self.assertIn("hello", text_blob)

    def test_build_error_prediction(self):
        store = SimilarStore(
            store_id="S1",
            store_name="店铺1",
            similarity_score=0.9,
            avg_sales=1234.0,
            satellite_image_path="/tmp/x.jpg",
        )
        out = build_error_prediction(store, RuntimeError("mock fail"))
        self.assertEqual(out["reference_store"], "店铺1")
        self.assertEqual(out["reference_sales"], 1234.0)
        self.assertEqual(out["similarity_score"], 0.9)
        self.assertTrue(out["prediction_text"].startswith("Error:"))

    def test_build_prediction_prompt_includes_reference_and_new_store_fields(self):
        store = SimilarStore(
            store_id="S1",
            store_name="参考店A",
            similarity_score=0.95,
            avg_sales=1234567.0,
            satellite_image_path="/tmp/s1.jpg",
            population=98765,
            store_location="駅前",
            store_type="Building",
            complex_facilities="Yes",
            parking="No",
            storefront_area=88.5,
            rent=321000.0,
            poi_office=11,
            poi_industrial=22,
            poi_education=33,
            poi_retail=44,
            poi_tourism=55,
        )
        new_store_attrs = {
            "population": 55555,
            "store_location": "商店街",
            "store_type": "Roadside",
            "complex_facilities": "No",
            "parking": "Yes",
            "storefront_area": 120,
            "rent": 500000,
            "poi_counts": {
                "office": 1,
                "industrial_logistics": 2,
                "education_culture": 3,
                "retail_dining": 4,
                "tourism": 5,
            },
        }

        prompt = build_prediction_prompt(new_store_attrs, store)
        self.assertIn("参考店A", prompt)
        self.assertIn("1234567 units/month", prompt)
        self.assertIn('"crowd flow around the store": 98765', prompt)
        self.assertIn('"store location category": "駅前"', prompt)
        self.assertIn('"store type / building form": "Roadside"', prompt)
        self.assertIn('"located in complex facility": "No"', prompt)
        self.assertIn('"parking availability": "Yes"', prompt)
        self.assertIn('"sales floor area": 120', prompt)
        self.assertIn("Machine Learning Model Forecast (numeric):", prompt)
        self.assertIn("<Sample>", prompt)


if __name__ == "__main__":
    unittest.main()
