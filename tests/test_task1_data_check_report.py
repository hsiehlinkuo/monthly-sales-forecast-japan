import unittest
from unittest.mock import patch

from task1_monthly_prediction.nodes.data_check import DataChecker


class Task1DataCheckReportTests(unittest.TestCase):
    def _make_checker(self) -> DataChecker:
        checker = DataChecker.__new__(DataChecker)
        checker.shop_id = "330155"
        checker.shop_name = "测试店"
        return checker

    @patch("task1_monthly_prediction.nodes.data_check.PREDICT_MONTHS", ["202403"])
    @patch("task1_monthly_prediction.nodes.data_check.TRAIN_MONTHS", ["202401", "202402"])
    def test_compare_and_report_calculates_missing_sales_and_promo(self):
        checker = self._make_checker()
        checker.check_raw_data = lambda: {
            "sales": {"available": True, "months": ["202401", "202402", "202403"]},
            "traffic": {"available": True, "months": ["202401"]},
            "promotion": {"available": True, "months": ["202401", "202402", "202403"]},
            "satellite": {"available": True, "path": "/tmp/x.png"},
        }
        checker.check_processed_data = lambda: {
            "sales_json": {"available": True, "months": ["202401"], "count": 1},
            "promotion_json": {"available": True, "months": ["202402"], "count": 1},
        }

        report = checker.compare_and_report()
        self.assertTrue(report["needs_generation"])
        self.assertEqual(report["missing"]["sales_json"], ["202402", "202403"])
        self.assertEqual(report["missing"]["promotion_json"], ["202401", "202403"])
        self.assertEqual(report["recommendation"], "需要生成 2 个月份的销量JSON")

    @patch("task1_monthly_prediction.nodes.data_check.PREDICT_MONTHS", ["202403"])
    @patch("task1_monthly_prediction.nodes.data_check.TRAIN_MONTHS", ["202401", "202402"])
    def test_compare_and_report_raw_sales_unavailable(self):
        checker = self._make_checker()
        checker.check_raw_data = lambda: {
            "sales": {"available": False, "months": []},
            "traffic": {"available": False, "months": []},
            "promotion": {"available": False, "months": []},
            "satellite": {"available": False, "path": None},
        }
        checker.check_processed_data = lambda: {
            "sales_json": {"available": False, "months": [], "count": 0},
            "promotion_json": {"available": False, "months": [], "count": 0},
        }

        report = checker.compare_and_report()
        self.assertFalse(report["needs_generation"])
        self.assertEqual(report["missing"]["sales_json"], [])
        self.assertEqual(report["missing"]["promotion_json"], [])
        self.assertEqual(report["recommendation"], "错误: 原始销量数据中没有该店铺的数据")


if __name__ == "__main__":
    unittest.main()
