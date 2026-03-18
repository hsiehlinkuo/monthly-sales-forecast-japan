import unittest

from task1_monthly_prediction.utils.prompt_builder_components import (
    build_prediction_input_text,
    build_prediction_tail_text,
    build_promotion_text,
    build_reflection_records_text,
    should_include_promotion,
    should_include_satellite,
)


class Task1PromptBuilderComponentsTests(unittest.TestCase):
    def test_include_conditions(self):
        self.assertTrue(should_include_satellite("输入32", "abc"))
        self.assertFalse(should_include_satellite("输入12", "abc"))
        self.assertFalse(should_include_satellite("输入32", None))

        self.assertTrue(should_include_promotion("输入32", {"x": 1}))
        self.assertTrue(should_include_promotion("输入52", {"x": 1}))
        self.assertFalse(should_include_promotion("输入42", {"x": 1}))
        self.assertFalse(should_include_promotion("输入32", None))

    def test_build_prediction_input_text_contains_key_fields(self):
        text = build_prediction_input_text(
            shop_id="330155",
            shop_name="蒲田店",
            sales_data={"current month": "202502", "sales level in current month": 7},
            trend_en="upward",
        )
        self.assertIn("Store identity", text)
        self.assertIn('"shop_id": "330155"', text)
        self.assertIn('"shop_name": "蒲田店"', text)
        self.assertIn('"current month": "202502"', text)
        self.assertIn("upward trend", text)

    def test_build_promotion_and_tail_text(self):
        promo_text = build_promotion_text({"sales promotion in current month": ["A"]})
        self.assertIn("Sales promotion data", promo_text)
        self.assertIn('"sales promotion in current month"', promo_text)
        self.assertIn("</Input Data>", build_prediction_tail_text())

    def test_build_reflection_records_text(self):
        text = build_reflection_records_text([{"month": "202402", "summary": "x"}])
        self.assertIn("Historical Reflection Records", text)
        self.assertIn("Record 1", text)
        self.assertIn('"month": "202402"', text)


if __name__ == "__main__":
    unittest.main()
