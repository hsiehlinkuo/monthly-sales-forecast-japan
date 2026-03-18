import unittest
from unittest.mock import patch

from task1_monthly_prediction.utils.data_loader import DataLoader


class Task1DataLoaderPromptSelectionTests(unittest.TestCase):
    def _make_loader(self) -> DataLoader:
        loader = DataLoader.__new__(DataLoader)
        loader.shop_id = "330155"
        loader.shop_name = "测试店"
        return loader

    @patch("task1_monthly_prediction.utils.data_loader.SHOPS_WITH_PROMOTION", ["330155"])
    def test_month_prompt_uses_monthly_promotion_payload(self):
        loader = self._make_loader()
        loader.load_sales_json = lambda month: {"surrounding crowd flow volume in current month": 100}
        loader.load_promotion_json = lambda month: {
            "sales promotion in current month": ["活动A"],
            "sales promotion in the next month": [],
        }
        prompt = loader.select_prompt_type_for_month(
            month="202502",
            has_satellite=True,
            has_traffic=True,
        )
        self.assertEqual(prompt, "输入32")

    @patch("task1_monthly_prediction.utils.data_loader.SHOPS_WITH_PROMOTION", ["330155"])
    def test_month_prompt_without_monthly_promotion_falls_back(self):
        loader = self._make_loader()
        loader.load_sales_json = lambda month: {"surrounding crowd flow volume in current month": 100}
        loader.load_promotion_json = lambda month: {
            "sales promotion in current month": [],
            "sales promotion in the next month": [],
        }
        prompt = loader.select_prompt_type_for_month(
            month="202502",
            has_satellite=True,
            has_traffic=True,
        )
        self.assertEqual(prompt, "输入42")

    @patch("task1_monthly_prediction.utils.data_loader.SHOPS_WITH_PROMOTION", ["330155"])
    def test_month_prompt_without_satellite_uses_input11(self):
        loader = self._make_loader()
        loader.load_sales_json = lambda month: {"surrounding crowd flow volume in current month": 100}
        loader.load_promotion_json = lambda month: {
            "sales promotion in current month": ["活动A"],
            "sales promotion in the next month": [],
        }
        prompt = loader.select_prompt_type_for_month(
            month="202502",
            has_satellite=False,
            has_traffic=True,
        )
        self.assertEqual(prompt, "输入11")


if __name__ == "__main__":
    unittest.main()
