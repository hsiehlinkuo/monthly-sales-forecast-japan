import unittest

from task1_monthly_prediction.run_components import (
    build_monthly_display_rows,
    build_report_payload,
    resolve_month_ranges,
)


class Task1RunComponentsTests(unittest.TestCase):
    def test_resolve_month_ranges(self):
        train, predict = resolve_month_ranges(
            train_months_arg=None,
            predict_months_arg=["202503"],
            default_train=["202401", "202402"],
            default_predict=["202501", "202502"],
        )
        self.assertEqual(train, ["202401", "202402"])
        self.assertEqual(predict, ["202503"])

    def test_build_report_payload(self):
        evaluation = {
            "train_metrics": {"count": 10, "qwk": 0.8, "accuracy": 0.7},
            "predict_reflection_metrics": {"count": 3, "qwk": 0.6},
            "predict_initial_metrics": {"qwk": 0.5},
            "train_results": [{"month": "202401"}],
            "predict_results_initial": [{"month": "202501"}],
            "predict_results_with_reflection": [{"month": "202501"}],
        }
        report = build_report_payload(
            evaluation=evaluation,
            shop_name="蒲田店",
            shop_id="330155",
            report_time="2026-03-17T12:00:00",
        )
        self.assertEqual(report["shop_id"], "330155")
        self.assertEqual(report["shop_name"], "蒲田店")
        self.assertEqual(report["summary"]["train_samples"], 10)
        self.assertEqual(report["summary"]["predict_samples"], 3)
        self.assertEqual(report["summary"]["train_qwk"], 0.8)
        self.assertEqual(report["summary"]["predict_initial_qwk"], 0.5)

    def test_build_monthly_display_rows(self):
        report = {
            "predict_results": {
                "initial": [{"month": "202501", "next_month": "202502", "predicted_level": 6, "actual_level": 7}],
                "with_reflection": [{"month": "202501", "next_month": "202502", "predicted_level": 8}],
            }
        }
        evaluation = {
            "predict_results_with_sales": [{"month": "202501", "actual_sales": 1234567}],
        }
        rows = build_monthly_display_rows(
            report=report,
            evaluation=evaluation,
            level_to_sales={8: 1400000},
        )
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["next_month"], "202502")
        self.assertEqual(row["init_pred"], 6)
        self.assertEqual(row["refl_pred"], 8)
        self.assertEqual(row["actual"], 7)
        self.assertEqual(row["pred_sales_str"], "1,400,000")
        self.assertEqual(row["real_sales_str"], "1,234,567")


if __name__ == "__main__":
    unittest.main()
