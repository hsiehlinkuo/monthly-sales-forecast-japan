import unittest

from task1_monthly_prediction.utils.task1_prompt_registry import (
    PROMPT_SPECS,
    get_prompt_spec,
    select_prompt_type_by_capabilities,
)


class Task1PromptRegistryTests(unittest.TestCase):
    def test_registry_contains_all_prompt_types(self):
        self.assertEqual(
            set(PROMPT_SPECS.keys()),
            {"输入11", "输入12", "输入22", "输入32", "输入42", "输入52"},
        )

    def test_input32_capabilities(self):
        spec = get_prompt_spec("输入32")
        self.assertTrue(spec.requires_satellite)
        self.assertTrue(spec.requires_traffic)
        self.assertTrue(spec.requires_promotion)
        self.assertIn("promotion", spec.reasoning_sections)

    def test_input11_has_no_optional_requirements(self):
        spec = get_prompt_spec("输入11")
        self.assertFalse(spec.requires_satellite)
        self.assertFalse(spec.requires_traffic)
        self.assertFalse(spec.requires_promotion)
        self.assertEqual(spec.reasoning_style, "dominant_driver")

    def test_select_prompt_type_by_capabilities(self):
        self.assertEqual(
            select_prompt_type_by_capabilities(
                has_satellite=True,
                has_traffic=True,
                has_promotion=True,
            ),
            "输入32",
        )
        self.assertEqual(
            select_prompt_type_by_capabilities(
                has_satellite=True,
                has_traffic=True,
                has_promotion=False,
            ),
            "输入42",
        )
        self.assertEqual(
            select_prompt_type_by_capabilities(
                has_satellite=True,
                has_traffic=False,
                has_promotion=True,
            ),
            "输入52",
        )
        self.assertEqual(
            select_prompt_type_by_capabilities(
                has_satellite=True,
                has_traffic=False,
                has_promotion=False,
            ),
            "输入22",
        )
        self.assertEqual(
            select_prompt_type_by_capabilities(
                has_satellite=False,
                has_traffic=True,
                has_promotion=True,
                no_satellite_prompt="输入11",
            ),
            "输入11",
        )


if __name__ == "__main__":
    unittest.main()
