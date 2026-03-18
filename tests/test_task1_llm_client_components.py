import unittest

from task1_monthly_prediction.utils.llm_client_components import (
    drop_image_content,
    has_image_content,
    normalize_messages_for_chat,
    parse_json_response,
)


class Task1LLMClientComponentsTests(unittest.TestCase):
    def test_normalize_messages_for_non_vision(self):
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "hello"},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}},
                ],
            }
        ]
        normalized = normalize_messages_for_chat(messages, supports_vision=False)
        self.assertEqual(len(normalized), 1)
        self.assertEqual(normalized[0]["role"], "user")
        self.assertIsInstance(normalized[0]["content"], str)
        self.assertIn("hello", normalized[0]["content"])
        self.assertIn("[Image: satellite map]", normalized[0]["content"])

    def test_image_helpers(self):
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "t"},
                    {"type": "image_url", "image_url": {"url": "x"}},
                ],
            }
        ]
        self.assertTrue(has_image_content(messages))
        stripped = drop_image_content(messages)
        self.assertFalse(has_image_content(stripped))
        self.assertEqual(stripped[0]["content"], [{"type": "text", "text": "t"}])

    def test_parse_json_response(self):
        self.assertEqual(parse_json_response('{"a":1}')["a"], 1)
        self.assertEqual(parse_json_response("x\n```json\n{\"b\":2}\n```")["b"], 2)
        self.assertEqual(parse_json_response("prefix {\"c\":3} suffix")["c"], 3)
        failed = parse_json_response("no json here")
        self.assertTrue(failed.get("parse_error"))
        self.assertIn("raw_response", failed)


if __name__ == "__main__":
    unittest.main()
