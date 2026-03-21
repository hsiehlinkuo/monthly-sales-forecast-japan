import unittest
from unittest.mock import patch

from task1_monthly_prediction.utils.data_checker import DataChecker


class _FakeNodeChecker:
    def __init__(self, shop_name=None, shop_id=None):
        self.shop_id = shop_id or "330155"
        self.shop_name = shop_name or "蒲田店"

    def check_raw_data(self):
        return {
            "sales": {"available": True, "months": ["202401", "202402"]},
            "traffic": {"available": True, "months": ["202401"]},
            "promotion": {"available": False, "months": []},
            "satellite": {"available": True, "path": "/tmp/x.png"},
        }

    def check_processed_data(self):
        return {
            "sales_json": {"available": True, "months": ["202401"], "count": 1},
            "promotion_json": {"available": False, "months": [], "count": 0},
        }

    def compare_and_report(self):
        return {
            "missing": {
                "sales_json": ["202402"],
                "promotion_json": [],
            }
        }


class Task1UtilsDataCheckerTests(unittest.TestCase):
    @patch("task1_monthly_prediction.utils.data_checker.NodeDataChecker", _FakeNodeChecker)
    @patch("task1_monthly_prediction.utils.data_checker.PROMOTION_CSV")
    @patch("task1_monthly_prediction.utils.data_checker.TRAFFIC_CSV")
    def test_check_raw_data_mapping(self, mock_traffic_csv, mock_promo_csv):
        mock_traffic_csv.exists.return_value = True
        mock_promo_csv.exists.return_value = False
        checker = DataChecker(shop_id="330155")
        raw = checker.check_raw_data()
        self.assertTrue(raw["sales"]["exists"])
        self.assertEqual(raw["sales"]["months"], ["202401", "202402"])
        self.assertTrue(raw["traffic"]["exists"])
        self.assertTrue(raw["traffic"]["has_shop"])
        self.assertTrue(raw["satellite"]["exists"])
        self.assertFalse(raw["promotion"]["exists"])
        self.assertFalse(raw["promotion"]["has_shop"])

    @patch("task1_monthly_prediction.utils.data_checker.NodeDataChecker", _FakeNodeChecker)
    @patch("task1_monthly_prediction.utils.data_checker.MonthlyFeatureStore.get_shop_availability")
    def test_check_processed_data_mapping(self, mock_get_availability):
        from task1_monthly_prediction.utils.monthly_feature_store import ShopAvailability

        mock_get_availability.return_value = ShopAvailability(
            shop_id="330155",
            shop_name="蒲田店",
            has_satellite=True,
            has_traffic=True,
            has_promotion=False,
            available_months=["202401"],
        )
        checker = DataChecker(shop_id="330155")
        processed = checker.check_processed_data()
        self.assertTrue(processed["sales"]["exists"])
        self.assertEqual(processed["sales"]["months"], ["202401"])
        self.assertTrue(processed["sales"]["has_traffic"])
        self.assertFalse(processed["promotion"]["exists"])

    @patch("task1_monthly_prediction.utils.data_checker.NodeDataChecker", _FakeNodeChecker)
    def test_find_missing_months_mapping(self):
        checker = DataChecker(shop_id="330155")
        missing = checker.find_missing_months()
        self.assertEqual(missing["sales"], ["202402"])
        self.assertEqual(missing["promotion"], [])

    @patch("task1_monthly_prediction.utils.data_checker.NodeDataChecker", _FakeNodeChecker)
    def test_ensure_data_ready_status_partial(self):
        checker = DataChecker(shop_id="330155")
        checker.check_raw_data = lambda: {
            "sales": {"exists": True, "months": ["202401", "202402"]},
            "traffic": {"exists": True, "has_shop": True},
            "satellite": {"exists": True},
            "promotion": {"exists": False, "has_shop": False},
        }
        checker.check_processed_data = lambda: {
            "sales": {"exists": True, "months": ["202401"], "has_traffic": True},
            "promotion": {"exists": False, "months": []},
        }
        checker.find_missing_months = lambda: {"sales": ["202402"], "promotion": []}

        ready = checker.ensure_data_ready()
        self.assertEqual(ready["status"], "partial")
        self.assertEqual(ready["shop_id"], "330155")
        self.assertTrue(ready["has_satellite"])
        self.assertTrue(ready["has_traffic"])


if __name__ == "__main__":
    unittest.main()
