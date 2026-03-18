import unittest

import pandas as pd

from task1_monthly_prediction.nodes.data_check_sales_components import (
    extract_positive_months_from_row,
    find_shop_row_in_stats,
    is_month_column,
    normalize_shop_code_series,
)


class Task1DataCheckSalesComponentsTests(unittest.TestCase):
    def test_normalize_shop_code_series(self):
        series = pd.Series([330155.0, "271122", 330090.0])
        normalized = normalize_shop_code_series(series)
        self.assertEqual(normalized.tolist(), ["330155", "271122", "330090"])

    def test_find_shop_row_in_stats(self):
        df = pd.DataFrame(
            {
                "店舗名": ["蒲田店", "新宿店"],
                "店舗コード": [330155.0, 330090.0],
                "202401": [100, 200],
            }
        )
        by_name = find_shop_row_in_stats(df, "蒲田店", None)
        self.assertEqual(len(by_name), 1)
        self.assertEqual(by_name.iloc[0]["店舗名"], "蒲田店")

        by_id = find_shop_row_in_stats(df, None, "330090")
        self.assertEqual(len(by_id), 1)
        self.assertEqual(by_id.iloc[0]["店舗名"], "新宿店")

    def test_extract_positive_months_from_row(self):
        row = pd.Series({"202401": 100, "202402": 0, "202403": None, "note": "x"})
        months = extract_positive_months_from_row(row, row.index)
        self.assertEqual(months, ["202401"])

    def test_is_month_column(self):
        self.assertTrue(is_month_column("202401"))
        self.assertFalse(is_month_column("20241"))
        self.assertFalse(is_month_column("note"))


if __name__ == "__main__":
    unittest.main()
