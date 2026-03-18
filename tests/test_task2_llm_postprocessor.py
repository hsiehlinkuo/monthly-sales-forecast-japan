import unittest

from task2_newstore_prediction.models.store import SimilarStore
from task2_newstore_prediction.services.prediction_components.llm_postprocessor import (
    aggregate_llm_predictions,
    parse_llm_output,
)


def _make_store(store_id: str, avg_sales: float) -> SimilarStore:
    return SimilarStore(
        store_id=store_id,
        store_name=f"Store-{store_id}",
        similarity_score=0.9,
        avg_sales=avg_sales,
        satellite_image_path="x.png",
    )


class Task2LlmPostProcessorTests(unittest.TestCase):
    def test_parse_llm_output_valid_json(self):
        text = """
        some prefix
        {"reasoning for the monthly average sales of the new store": ["a", "b"],
         "predicted monthly average sales of the new store": 1234567}
        """
        parsed = parse_llm_output(text)
        self.assertEqual(parsed["top1_prediction"], 1234567.0)
        self.assertIn("a b", parsed["reasoning"])

    def test_parse_llm_output_invalid_returns_empty(self):
        parsed = parse_llm_output("not-json")
        self.assertEqual(parsed, {})

    def test_aggregate_llm_predictions_success(self):
        stores = [_make_store("1", 100), _make_store("2", 200), _make_store("3", 300)]
        llm_predictions = [
            {
                "reference_store": "S1",
                "reference_sales": 100,
                "similarity_score": 0.9,
                "prediction_text": '{"reasoning for the monthly average sales of the new store":["r1"],'
                '"predicted monthly average sales of the new store":1000}',
            },
            {
                "reference_store": "S2",
                "reference_sales": 200,
                "similarity_score": 0.8,
                "prediction_text": '{"reasoning for the monthly average sales of the new store":["r2"],'
                '"predicted monthly average sales of the new store":1200}',
            },
        ]
        summary = aggregate_llm_predictions(stores, llm_predictions)
        self.assertEqual(summary.top1_prediction, 1000.0)
        self.assertEqual(summary.top2_avg, 1100.0)
        self.assertEqual(stores[0].predicted_sales, 1000.0)
        self.assertEqual(stores[1].predicted_sales, 1200.0)
        self.assertTrue(summary.parsed_predictions)

    def test_aggregate_llm_predictions_fallback(self):
        stores = [_make_store("1", 100), _make_store("2", 200), _make_store("3", 300)]
        summary = aggregate_llm_predictions(stores, [])
        self.assertEqual(summary.top1_prediction, 100.0)
        self.assertEqual(summary.top2_avg, 150.0)
        self.assertIn("baseline", summary.combined_reasoning)
        self.assertEqual(summary.parsed_predictions, [])


if __name__ == "__main__":
    unittest.main()

