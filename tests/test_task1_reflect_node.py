import unittest
from unittest.mock import patch

from task1_monthly_prediction.nodes.reflect import reflect_on_prediction


class _FakeBuilder:
    SYSTEM_PROMPT = "sys"

    def __init__(self, _prompt_type):
        pass

    def build_reflection_true_messages(self, **kwargs):
        return [{"role": "user", "content": "ok"}]

    def build_reflection_messages(self, **kwargs):
        return [{"role": "user", "content": "bad"}]


class _FakeClient:
    def predict(self, messages, system_prompt):
        return {"why wrong": "accurate estimate"}


class Task1ReflectNodeTests(unittest.TestCase):
    @patch("task1_monthly_prediction.nodes.reflect._save_reflection")
    @patch("task1_monthly_prediction.nodes.reflect.LLMClient", _FakeClient)
    @patch("task1_monthly_prediction.nodes.reflect.PromptBuilder", _FakeBuilder)
    def test_reflect_uses_next_month_from_prediction(self, _mock_save):
        state = {
            "shop_id": "330155",
            "shop_data": {"prompt_type": "输入22"},
            "current_month_data": {
                "month": "202501",
                "sales_json": {},
                "trend": "upward",
                "actual_level": 8,
                "prompt_type": "输入22",
            },
            "current_prediction": {
                "month": "202501",
                "next_month": "202502",
                "predicted_level": 8,
                "reasoning": ["r1"],
                "raw_response": {"k": 1},
            },
            "reflections": {},
            "train_results": [],
        }

        out = reflect_on_prediction(state)
        self.assertEqual(out["train_results"][0]["next_month"], "202502")
        self.assertEqual(out["reflections"]["202501"]["next month"], "202502")


if __name__ == "__main__":
    unittest.main()
