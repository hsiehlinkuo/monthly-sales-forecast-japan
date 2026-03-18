import unittest

from task1_monthly_prediction.nodes.data_check_components import (
    build_compare_report,
    build_processed_entry,
    build_recommendation,
    compute_missing_months,
    compute_needed_months,
    extract_promotion_months,
    extract_traffic_months,
)


class Task1DataCheckComponentsTests(unittest.TestCase):
    def test_compute_needed_months_intersection(self):
        needed = compute_needed_months(
            train_months=["202401", "202402"],
            predict_months=["202403"],
            raw_sales_months=["202402", "202403", "202404"],
        )
        self.assertEqual(needed, {"202402", "202403"})

    def test_compute_missing_months_with_promotion(self):
        missing_sales, missing_promo = compute_missing_months(
            needed_months=["202402", "202403"],
            processed_sales_months=["202402"],
            promotion_available=True,
            processed_promotion_months=["202403"],
        )
        self.assertEqual(missing_sales, ["202403"])
        self.assertEqual(missing_promo, ["202402"])

    def test_compute_missing_months_without_promotion(self):
        missing_sales, missing_promo = compute_missing_months(
            needed_months=["202402", "202403"],
            processed_sales_months=["202403"],
            promotion_available=False,
            processed_promotion_months=[],
        )
        self.assertEqual(missing_sales, ["202402"])
        self.assertEqual(missing_promo, [])

    def test_build_recommendation(self):
        self.assertEqual(
            build_recommendation(raw_sales_available=False, missing_sales_count=2),
            "错误: 原始销量数据中没有该店铺的数据",
        )
        self.assertEqual(
            build_recommendation(raw_sales_available=True, missing_sales_count=2),
            "需要生成 2 个月份的销量JSON",
        )
        self.assertEqual(
            build_recommendation(raw_sales_available=True, missing_sales_count=0),
            "数据完整，可以开始预测",
        )

    def test_extract_traffic_months(self):
        months = extract_traffic_months(["2024-01", "202401", "bad", None, 1])
        self.assertEqual(months, ["202401"])

    def test_extract_promotion_months(self):
        months = extract_promotion_months(["202401", "202401", None, "", "nan", 202402])
        self.assertEqual(months, ["202401", "202402"])

    def test_build_processed_entry(self):
        entry = build_processed_entry(months=["202401"], parquet_exists=False)
        self.assertTrue(entry["available"])
        self.assertEqual(entry["count"], 1)
        self.assertFalse(entry["parquet"])

        entry2 = build_processed_entry(months=[], parquet_exists=True)
        self.assertTrue(entry2["available"])
        self.assertEqual(entry2["count"], 0)
        self.assertTrue(entry2["parquet"])

    def test_build_compare_report(self):
        report = build_compare_report(
            shop_id="330155",
            shop_name="测试店",
            raw={"sales": {"available": True}},
            processed={"sales_json": {"count": 1}},
            missing_sales=["202402"],
            missing_promo=["202401"],
        )
        self.assertEqual(report["shop_id"], "330155")
        self.assertTrue(report["needs_generation"])
        self.assertEqual(report["missing"]["sales_json"], ["202402"])
        self.assertEqual(report["missing"]["promotion_json"], ["202401"])
        self.assertEqual(report["recommendation"], "需要生成 1 个月份的销量JSON")


if __name__ == "__main__":
    unittest.main()
