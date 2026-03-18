import unittest

from task1_monthly_prediction.nodes.reflect_components import (
    build_reflect_state_update,
    build_reflection_record,
    build_train_result,
    calculate_error_and_correctness,
    extract_prediction_context,
    normalize_predicted_level,
)


class Task1ReflectComponentsTests(unittest.TestCase):
    def test_normalize_predicted_level(self):
        self.assertEqual(normalize_predicted_level(None), 0)
        self.assertEqual(normalize_predicted_level(7), 7)

    def test_calculate_error_and_correctness(self):
        error, ok = calculate_error_and_correctness(8, 8)
        self.assertEqual(error, 0)
        self.assertTrue(ok)

        error2, ok2 = calculate_error_and_correctness(0, 8)
        self.assertEqual(error2, -8)
        self.assertFalse(ok2)

    def test_extract_prediction_context(self):
        ctx = extract_prediction_context(
            {"month": "202501", "next_month": "202502", "predicted_level": 7, "raw_response": {"x": 1}, "reasoning": "r"}
        )
        self.assertEqual(ctx["next_month"], "202502")
        self.assertEqual(ctx["predicted_level"], 7)
        self.assertEqual(ctx["raw_response"], {"x": 1})
        self.assertEqual(ctx["reasoning"], ["r"])

        class _Obj:
            next_month = "202503"
            predicted_level = 8
            raw_response = {"ok": True}
            reasoning = ["a"]

        ctx2 = extract_prediction_context(_Obj())
        self.assertEqual(ctx2["next_month"], "202503")
        self.assertEqual(ctx2["predicted_level"], 8)
        self.assertEqual(ctx2["reasoning"], ["a"])

    def test_build_reflection_record_when_correct(self):
        out = build_reflection_record(
            next_month="202502",
            actual_level=9,
            predicted_level=9,
            error=0,
            is_correct=True,
            llm_result={},
            original_reasoning=["r1", "r2"],
        )
        self.assertEqual(out["relative error"], 0)
        self.assertEqual(out["why wrong"], "accurate estimate")
        self.assertEqual(
            out["revised reasoning"]["reasoning of the sales in the next month"],
            ["r1", "r2"],
        )

    def test_build_reflection_record_when_wrong(self):
        out = build_reflection_record(
            next_month="202502",
            actual_level=9,
            predicted_level=6,
            error=-3,
            is_correct=False,
            llm_result={
                "why wrong": "holiday impact missed",
                "revision process": ["step1", "step2"],
                "revised reasoning": {"reasoning": "single line"},
            },
            original_reasoning=[],
        )
        self.assertEqual(out["relative error"], -3)
        self.assertEqual(out["why wrong"], "holiday impact missed")
        self.assertEqual(out["revision process"], "step1 step2")
        self.assertEqual(
            out["revised reasoning"]["reasoning of the sales in the next month"],
            ["single line"],
        )

    def test_build_train_result_and_state_update(self):
        train_result = build_train_result(
            month="202501",
            next_month="202502",
            predicted_level=7,
            actual_level=8,
            error=-1,
            is_correct=False,
        )
        out = build_reflect_state_update(
            current_reflections={"202401": {"k": 1}},
            month="202501",
            reflection={"ref": True},
            current_train_results=[{"month": "202401"}],
            train_result=train_result,
        )
        self.assertIn("202401", out["reflections"])
        self.assertIn("202501", out["reflections"])
        self.assertEqual(len(out["train_results"]), 2)
        self.assertEqual(out["train_results"][1]["error"], -1)


if __name__ == "__main__":
    unittest.main()
