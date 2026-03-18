import unittest
from types import SimpleNamespace
from unittest.mock import patch

from task1_monthly_prediction.utils.llm_client import LLMClient


class _FakeCompletions:
    def __init__(self):
        self.last_kwargs = None

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"ok": true}'))]
        )


class Task1LLMClientTests(unittest.TestCase):
    @patch("task1_monthly_prediction.utils.llm_client.emit_active_event", lambda *a, **k: None)
    def test_predict_drops_image_after_first_failure_within_same_call(self):
        client = LLMClient.__new__(LLMClient)
        client.model = "test-model"
        client.supports_vision = True

        calls = []

        def _fake_chat(messages, system_prompt=None, temperature=None):
            calls.append(messages)
            if len(calls) == 1:
                raise RuntimeError("image transport failed")
            return '{"next month":"202502","sales level in the next month":3}'

        client.chat = _fake_chat

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "input"},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,xxx"}},
                ],
            }
        ]

        result = client.predict(messages=messages, system_prompt="sys", max_retries=1)
        self.assertFalse(result.get("parse_error", False))
        self.assertEqual(len(calls), 2)

        first_parts = calls[0][0]["content"]
        second_parts = calls[1][0]["content"]
        self.assertTrue(any(p.get("type") == "image_url" for p in first_parts))
        self.assertFalse(any(p.get("type") == "image_url" for p in second_parts))

    def test_chat_flattens_multimodal_for_non_vision_model(self):
        completions = _FakeCompletions()
        client = LLMClient.__new__(LLMClient)
        client.model = "test-model"
        client.supports_vision = False
        client.client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

        response_text = client.chat(
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "hello"},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,yyy"}},
                    ],
                }
            ],
            system_prompt="system",
            temperature=0.2,
        )

        self.assertEqual(response_text, '{"ok": true}')
        sent_messages = completions.last_kwargs["messages"]
        self.assertEqual(sent_messages[0]["role"], "system")
        self.assertEqual(sent_messages[0]["content"], "system")
        self.assertEqual(sent_messages[1]["role"], "user")
        self.assertIsInstance(sent_messages[1]["content"], str)
        self.assertIn("hello", sent_messages[1]["content"])
        self.assertIn("[Image: satellite map]", sent_messages[1]["content"])


if __name__ == "__main__":
    unittest.main()
