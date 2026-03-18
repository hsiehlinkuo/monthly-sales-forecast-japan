import unittest

from task1_monthly_prediction.nodes.evaluate_components import (
    add_real_sales_amounts_with_lookup,
    add_sales_conversion,
    build_evaluation_payload,
    calculate_level_metrics,
    calculate_sales_metrics_with_lookup,
    quadratic_weighted_kappa,
)


class Task1EvaluateComponentsTests(unittest.TestCase):
    def test_add_sales_conversion(self):
        out = add_sales_conversion(
            [
                {"month": "202401", "next_month": "202402", "predicted_level": 3, "actual_level": 4},
                {"month": "202402", "next_month": "202403", "predicted_level": 2, "actual_level": None},
            ],
            level_to_sales={2: 200, 3: 300, 4: 400},
        )
        self.assertEqual(out[0]["predicted_sales"], 300)
        self.assertEqual(out[0]["actual_sales"], 400)
        self.assertEqual(out[1]["predicted_sales"], 200)
        self.assertIsNone(out[1]["actual_sales"])

    def test_add_real_sales_amounts_with_lookup(self):
        sales_map = {"202402": 1234.5}
        out = add_real_sales_amounts_with_lookup(
            [{"month": "202401", "next_month": "202402", "predicted_level": 3, "actual_level": 4}],
            get_real_sales_amount_fn=lambda month: sales_map.get(month),
            level_to_sales={3: 300, 4: 400},
        )
        self.assertEqual(out[0]["predicted_sales"], 300)
        self.assertEqual(out[0]["actual_sales"], 1234.5)
        self.assertEqual(out[0]["actual_sales_from_level"], 400)

    def test_quadratic_weighted_kappa_perfect(self):
        score = quadratic_weighted_kappa([1, 2, 3], [1, 2, 3], 1, 20)
        self.assertEqual(score, 1.0)

    def test_calculate_level_metrics(self):
        metrics = calculate_level_metrics(
            [
                {"predicted_level": 1, "actual_level": 1},
                {"predicted_level": 2, "actual_level": 2},
            ]
        )
        self.assertEqual(metrics["count"], 2)
        self.assertEqual(metrics["qwk"], 1.0)
        self.assertEqual(metrics["accuracy"], 1.0)
        self.assertEqual(metrics["mae"], 0.0)
        self.assertEqual(metrics["mape"], 0.0)
        self.assertEqual(metrics["wmape"], 0.0)

    def test_calculate_level_metrics_empty(self):
        self.assertEqual(calculate_level_metrics([]), {})
        self.assertEqual(calculate_level_metrics([{"predicted_level": None, "actual_level": 2}]), {})

    def test_calculate_sales_metrics_with_lookup(self):
        sales_map = {"202402": 120.0, "202403": 180.0}
        metrics = calculate_sales_metrics_with_lookup(
            [
                {"predicted_level": 1, "actual_level": 1, "next_month": "202402"},
                {"predicted_level": 2, "actual_level": 2, "next_month": "202403"},
            ],
            get_real_sales_amount_fn=lambda month: sales_map.get(month),
            level_to_sales={1: 100, 2: 200},
        )
        self.assertEqual(metrics["count"], 2)
        self.assertEqual(metrics["qwk"], 1.0)
        self.assertEqual(metrics["accuracy"], 1.0)
        self.assertEqual(metrics["mae"], 20.0)
        self.assertEqual(metrics["mape"], 13.89)
        self.assertEqual(metrics["wmape"], 13.33)

    def test_calculate_sales_metrics_with_lookup_no_valid_rows(self):
        metrics = calculate_sales_metrics_with_lookup(
            [{"predicted_level": 1, "actual_level": 1, "next_month": ""}],
            get_real_sales_amount_fn=lambda _: 0,
            level_to_sales={1: 100},
        )
        self.assertEqual(metrics, {})

    def test_build_evaluation_payload(self):
        payload = build_evaluation_payload(
            shop_id="S1",
            shop_name="Shop A",
            train_results=[{"x": 1}],
            predict_initial=[{"y": 1}],
            predict_with_reflection=[{"z": 1}],
            predict_with_sales=[{"sales": 1}],
            train_metrics_level={"count": 1},
            initial_metrics_level={"count": 2},
            reflection_metrics_level={"count": 3},
            initial_metrics_sales={"mae": 1.2},
            reflection_metrics_sales={"mae": 1.1},
        )
        self.assertEqual(payload["shop_id"], "S1")
        self.assertEqual(payload["shop_name"], "Shop A")
        self.assertEqual(payload["train_metrics"]["count"], 1)
        self.assertEqual(payload["predict_initial_metrics"]["mae"], 1.2)
        self.assertEqual(payload["predict_reflection_metrics"]["mae"], 1.1)
        self.assertEqual(payload["predict_results_with_sales"][0]["sales"], 1)


if __name__ == "__main__":
    unittest.main()
