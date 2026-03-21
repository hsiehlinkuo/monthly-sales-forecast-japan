import unittest
from unittest.mock import patch

from task1_monthly_prediction.utils.data_loader import DataLoader


class Task1DataLoaderPromptSelectionTests(unittest.TestCase):
    def _make_loader(self) -> DataLoader:
        loader = DataLoader.__new__(DataLoader)
        loader.shop_id = "330155"
        loader.shop_name = "测试店"
        return loader

    def test_month_prompt_uses_monthly_promotion_payload(self):
        loader = self._make_loader()
        with patch(
            "task1_monthly_prediction.utils.data_loader.MonthlyFeatureStore.get_prompt_type",
            return_value="输入32",
        ):
            prompt = loader.select_prompt_type_for_month(
                month="202502",
                has_satellite=True,
                has_traffic=True,
            )
        self.assertEqual(prompt, "输入32")

    def test_month_prompt_without_monthly_promotion_falls_back(self):
        loader = self._make_loader()
        with patch(
            "task1_monthly_prediction.utils.data_loader.MonthlyFeatureStore.get_prompt_type",
            return_value="输入42",
        ):
            prompt = loader.select_prompt_type_for_month(
                month="202502",
                has_satellite=True,
                has_traffic=True,
            )
        self.assertEqual(prompt, "输入42")

    def test_month_prompt_without_satellite_uses_input11(self):
        loader = self._make_loader()
        with patch(
            "task1_monthly_prediction.utils.data_loader.MonthlyFeatureStore.get_prompt_type",
            return_value="输入11",
        ):
            prompt = loader.select_prompt_type_for_month(
                month="202502",
                has_satellite=False,
                has_traffic=True,
            )
        self.assertEqual(prompt, "输入11")

    def test_store_level_prompt_without_satellite_uses_input11(self):
        loader = self._make_loader()
        prompt = loader.select_prompt_type(
            {
                "satellite": False,
                "traffic": True,
                "promotion": True,
            }
        )
        self.assertEqual(prompt, "输入11")


if __name__ == "__main__":
    unittest.main()
