import unittest

from task1_monthly_prediction.nodes.predict_components import (
    append_prediction_result,
    build_prediction_result_item,
    collect_same_month_reflections,
    extract_prediction_fields,
    normalize_reasoning,
)


class _ObjPrediction:
    def __init__(self):
        self.next_month = "202503"
        self.predicted_level = 8
        self.reasoning = "single reason"


class Task1PredictComponentsTests(unittest.TestCase):
    def test_collect_same_month_reflections(self):
        refs = {
            "202402": {"id": 1},
            "202502": {"id": 2},
            "202401": {"id": 3},
            "bad": {"id": 4},
        }
        out = collect_same_month_reflections(refs, "202602")
        self.assertEqual(len(out), 2)
        self.assertEqual({x["id"] for x in out}, {1, 2})

    def test_normalize_reasoning(self):
        self.assertEqual(normalize_reasoning(["a"]), ["a"])
        self.assertEqual(normalize_reasoning("a"), ["a"])
        self.assertEqual(normalize_reasoning(None), [])

    def test_extract_prediction_fields(self):
        d = extract_prediction_fields({"next_month": "202502", "predicted_level": 7, "reasoning": "x"})
        self.assertEqual(d["next_month"], "202502")
        self.assertEqual(d["predicted_level"], 7)
        self.assertEqual(d["reasoning"], ["x"])

        o = extract_prediction_fields(_ObjPrediction())
        self.assertEqual(o["next_month"], "202503")
        self.assertEqual(o["predicted_level"], 8)
        self.assertEqual(o["reasoning"], ["single reason"])

    def test_build_prediction_result_item(self):
        out = build_prediction_result_item(
            month="202501",
            next_month="202502",
            predicted_level=9,
            reasoning="r1",
            actual_level=8,
            raw_response={"ok": True},
        )
        self.assertEqual(out["month"], "202501")
        self.assertEqual(out["next_month"], "202502")
        self.assertEqual(out["reasoning"], ["r1"])
        self.assertIn("raw_response", out)

    def test_append_prediction_result(self):
        origin = [{"month": "202401"}]
        out = append_prediction_result(origin, {"month": "202402"})
        self.assertEqual(len(out), 2)
        self.assertEqual(len(origin), 1)


if __name__ == "__main__":
    unittest.main()
