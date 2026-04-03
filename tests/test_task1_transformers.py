import unittest

from api.service_layer.task1_components.transformers import (
    transform_report_format,
    transform_report_to_frontend_format,
)


class Task1TransformersTests(unittest.TestCase):
    def test_transform_report_to_frontend_format_with_sales(self):
        raw = {
            "shop_id": "330155",
            "shop_name": "蒲田店",
            "predict_reflection_metrics": {"mae": 1.2, "mape": 0.3, "wmape": 0.4},
            "predict_results_with_sales": [
                {
                    "next_month": "202402",
                    "predicted_sales": 123456.0,
                    "actual_sales": 120000.0,
                    "predicted_level": 5,
                }
            ],
            "predict_results_with_reflection": [
                {
                    "next_month": "202402",
                    "reasoning": ["完整推理1", "完整推理2"],
                }
            ],
        }
        out = transform_report_to_frontend_format(raw)
        self.assertEqual(out["storeId"], "330155")
        self.assertEqual(out["storeName"], "蒲田店")
        self.assertEqual(out["errorMetrics"]["mae"], 1.2)
        self.assertEqual(out["monthlyData"][0]["month"], "202402")
        self.assertEqual(out["monthlyData"][0]["predictionSales"], 123456.0)
        self.assertEqual(out["monthlyData"][0]["reasoning"], ["完整推理1", "完整推理2"])

    def test_transform_report_to_frontend_format_falls_back_to_month_when_next_month_missing(self):
        raw = {
            "shop_id": "330155",
            "shop_name": "蒲田店",
            "predict_reflection_metrics": {"mae": 1.2, "mape": 0.3, "wmape": 0.4},
            "predict_results_with_sales": [
                {
                    "month": "202401",
                    "next_month": None,
                    "predicted_sales": 123456.0,
                    "actual_sales": 120000.0,
                    "predicted_level": 5,
                }
            ],
        }
        out = transform_report_to_frontend_format(raw)
        self.assertEqual(out["monthlyData"][0]["month"], "202401")

    def test_transform_report_to_frontend_format_falls_back_to_predicted_level_when_reasoning_missing(self):
        raw = {
            "shop_id": "330155",
            "shop_name": "蒲田店",
            "predict_reflection_metrics": {"mae": 1.2, "mape": 0.3, "wmape": 0.4},
            "predict_results_with_sales": [
                {
                    "next_month": "202402",
                    "predicted_sales": 123456.0,
                    "actual_sales": 120000.0,
                    "predicted_level": 5,
                }
            ],
            "predict_results_with_reflection": [],
        }
        out = transform_report_to_frontend_format(raw)
        self.assertEqual(out["monthlyData"][0]["reasoning"], ["Predicted level: 5"])

    def test_transform_report_format_current_schema_path(self):
        raw = {
            "shop_id": "330155",
            "shop_name": "蒲田店",
            "train_metrics": {"count": 2, "qwk": 0.8},
            "predict_initial_metrics": {},
            "predict_reflection_metrics": {},
            "train_results": [],
            "predict_results_initial": [],
            "predict_results_with_reflection": [],
            "predict_results_with_sales": [],
        }
        out = transform_report_format(raw)
        self.assertEqual(out["shop_id"], "330155")
        self.assertIn("train_metrics", out)
        self.assertEqual(out["train_metrics"]["count"], 2)

    def test_transform_report_format_legacy_schema_path(self):
        raw = {
            "shop_id": "330155",
            "shop_name": "蒲田店",
            "summary": {
                "train_samples": 10,
                "predict_samples": 2,
                "train_qwk": 0.7,
                "train_accuracy": 0.6,
                "predict_initial_qwk": 0.5,
                "predict_reflection_qwk": 0.55,
            },
            "metrics": {
                "train": {"mae": 0.1, "mape": 0.2, "wmape": 0.3},
                "predict_initial": {"accuracy": 0.4, "mae": 0.5, "mape": 0.6, "wmape": 0.7},
                "predict_with_reflection": {
                    "accuracy": 0.45,
                    "mae": 0.55,
                    "mape": 0.65,
                    "wmape": 0.75,
                },
            },
            "train_results": [],
            "predict_results": {"initial": [], "with_reflection": []},
        }
        out = transform_report_format(raw)
        self.assertEqual(out["shop_id"], "330155")
        self.assertEqual(out["train_metrics"]["count"], 10)
        self.assertEqual(out["predict_reflection_metrics"]["count"], 2)

    def test_transformers_passthrough_generating(self):
        raw = {"status": "generating", "message": "x"}
        self.assertEqual(transform_report_format(raw), raw)
        self.assertEqual(transform_report_to_frontend_format(raw), raw)


if __name__ == "__main__":
    unittest.main()
