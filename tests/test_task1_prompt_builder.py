import unittest
from unittest.mock import patch

from task1_monthly_prediction.utils.prompt_builder import PromptBuilder


class Task1PromptBuilderTests(unittest.TestCase):
    @patch.object(PromptBuilder, "_load_template", return_value="<Role>template</Role>\n</Instruction>")
    def test_build_prediction_messages_with_satellite_and_promotion(self, _mock_tpl):
        builder = PromptBuilder("输入32")
        messages = builder.build_prediction_messages(
            shop_id="330155",
            shop_name="蒲田店",
            sales_data={"current month": "202502", "sales level in current month": 8},
            trend="上涨",
            satellite_base64="abc123",
            promotion_data={"sales promotion in current month": ["A"]},
        )

        self.assertEqual(len(messages), 1)
        content = messages[0]["content"]
        self.assertTrue(any(part.get("type") == "image_url" for part in content))

        full_text = "\n".join(part.get("text", "") for part in content if part.get("type") == "text")
        self.assertIn('"shop_id": "330155"', full_text)
        self.assertIn('"sales level in current month": 8', full_text)
        self.assertIn("upward trend", full_text)
        self.assertIn("Sales promotion data", full_text)

    @patch.object(PromptBuilder, "_load_template", return_value="<Role>template</Role>\n</Instruction>")
    def test_build_prediction_messages_without_optional_blocks(self, _mock_tpl):
        builder = PromptBuilder("输入12")
        messages = builder.build_prediction_messages(
            shop_id="330155",
            shop_name="蒲田店",
            sales_data={"current month": "202502"},
            trend="波动",
            satellite_base64="abc123",
            promotion_data={"sales promotion in current month": ["A"]},
        )
        content = messages[0]["content"]
        self.assertFalse(any(part.get("type") == "image_url" for part in content))
        full_text = "\n".join(part.get("text", "") for part in content if part.get("type") == "text")
        self.assertIn("fluctuating trend", full_text)
        self.assertNotIn("Sales promotion data", full_text)

    @patch.object(PromptBuilder, "_load_template", return_value="<Role>template</Role>\n</Instruction>")
    def test_build_prediction_with_reflection_inserts_block(self, _mock_tpl):
        builder = PromptBuilder("输入42")
        messages = builder.build_prediction_with_reflection_messages(
            shop_id="330155",
            shop_name="蒲田店",
            sales_data={"current month": "202502"},
            trend="下降",
            reflections=[{"month": "202402", "note": "x"}],
            satellite_base64=None,
            promotion_data=None,
        )

        content = messages[0]["content"]
        texts = [part.get("text", "") for part in content if part.get("type") == "text"]
        reflection_index = next(i for i, t in enumerate(texts) if "Historical Reflection Records" in t)
        tail_index = next(i for i, t in enumerate(texts) if "Please analyze and predict the sales level" in t)
        self.assertLess(reflection_index, tail_index)
        self.assertIn("downward trend", "\n".join(texts))


if __name__ == "__main__":
    unittest.main()
