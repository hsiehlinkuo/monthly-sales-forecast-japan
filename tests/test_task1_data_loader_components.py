import unittest
from unittest.mock import patch

import pandas as pd

from task1_monthly_prediction.utils.data_loader_components import (
    choose_prompt_type,
    has_promotion_in_month,
    has_traffic_in_sales_json,
)
from task1_monthly_prediction.utils.data_loader import DataLoader


class Task1DataLoaderComponentsTests(unittest.TestCase):
    def test_choose_prompt_type(self):
        self.assertEqual(
            choose_prompt_type(has_satellite=True, has_traffic=True, has_promotion=True),
            "输入32",
        )
        self.assertEqual(
            choose_prompt_type(has_satellite=True, has_traffic=True, has_promotion=False),
            "输入42",
        )
        self.assertEqual(
            choose_prompt_type(has_satellite=True, has_traffic=False, has_promotion=True),
            "输入52",
        )
        self.assertEqual(
            choose_prompt_type(has_satellite=True, has_traffic=False, has_promotion=False),
            "输入22",
        )
        self.assertEqual(
            choose_prompt_type(
                has_satellite=False,
                has_traffic=True,
                has_promotion=True,
                no_satellite_prompt="输入11",
            ),
            "输入11",
        )

    def test_has_traffic_in_sales_json(self):
        self.assertFalse(has_traffic_in_sales_json(None, True))
        self.assertFalse(has_traffic_in_sales_json({}, True))
        self.assertFalse(
            has_traffic_in_sales_json(
                {"surrounding crowd flow volume in current month": 123},
                False,
            )
        )
        self.assertTrue(
            has_traffic_in_sales_json(
                {"surrounding crowd flow volume in current month": 123},
                True,
            )
        )

    def test_has_promotion_in_month(self):
        promo = {
            "sales promotion in current month": ["a"],
            "sales promotion in the next month": [],
        }
        self.assertTrue(
            has_promotion_in_month(
                shop_id="330155",
                promotion_json=promo,
                shops_with_promotion=["330155", "271122"],
            )
        )
        self.assertFalse(
            has_promotion_in_month(
                shop_id="999999",
                promotion_json=promo,
                shops_with_promotion=["330155", "271122"],
            )
        )
        self.assertFalse(
            has_promotion_in_month(
                shop_id="330155",
                promotion_json={
                    "sales promotion in current month": [],
                    "sales promotion in the next month": [],
                },
                shops_with_promotion=["330155"],
            )
        )


class DataLoaderCacheTests(unittest.TestCase):
    @patch("task1_monthly_prediction.utils.data_loader.TRAFFIC_CSV")
    @patch("task1_monthly_prediction.utils.data_loader.pd.read_csv")
    def test_load_traffic_df_is_cached(self, mock_read_csv, mock_traffic_csv):
        DataLoader._traffic_df_cache = None
        mock_traffic_csv.exists.return_value = True
        mock_read_csv.return_value = pd.DataFrame({"store_name": ["A"], "store_CD": [1]})
        first = DataLoader._load_traffic_df()
        second = DataLoader._load_traffic_df()
        self.assertIs(first, second)
        self.assertEqual(mock_read_csv.call_count, 1)

    @patch("task1_monthly_prediction.utils.data_loader.SHOP_STATS_EXCEL")
    @patch("task1_monthly_prediction.utils.data_loader.pd.read_excel")
    def test_load_shop_stats_df_is_cached(self, mock_read_excel, mock_stats_excel):
        DataLoader._shop_stats_df_cache = None
        mock_stats_excel.exists.return_value = True
        mock_read_excel.return_value = pd.DataFrame({"店舗コード": [1], "店舗名": ["A"]})
        first = DataLoader._load_shop_stats_df()
        second = DataLoader._load_shop_stats_df()
        self.assertIs(first, second)
        self.assertEqual(mock_read_excel.call_count, 1)


if __name__ == "__main__":
    unittest.main()
