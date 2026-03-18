import unittest

from task1_monthly_prediction.parallel_components import (
    apply_pipeline_inputs,
    build_parallel_run_params,
    build_predict_initial_item,
    calc_api_workers,
    extract_stage_metrics,
    filter_months_present,
    normalize_dict_result,
    order_results_by_month,
    pick_last_or_none,
)


class Task1ParallelComponentsTests(unittest.TestCase):
    def test_calc_api_workers(self):
        self.assertEqual(calc_api_workers(0), 1)
        self.assertEqual(calc_api_workers(1), 1)
        self.assertEqual(calc_api_workers(2), 2)
        self.assertEqual(calc_api_workers(8), 2)

    def test_extract_stage_metrics(self):
        self.assertEqual(extract_stage_metrics({"a": 1}), {"dict_keys": ["a"], "size": 1})
        self.assertEqual(extract_stage_metrics([1, 2, 3]), {"size": 3})
        self.assertEqual(extract_stage_metrics((1, 2)), {"size": 2})
        self.assertEqual(extract_stage_metrics("x"), {})

    def test_build_predict_initial_item(self):
        month_data = {"month": "202502", "actual_level": 5}
        prediction = {"predicted_level": 4, "reasoning": ["x"], "next_month": "202503"}
        item = build_predict_initial_item(month_data, prediction)
        self.assertEqual(item["month"], "202502")
        self.assertEqual(item["next_month"], "202503")
        self.assertEqual(item["predicted_level"], 4)
        self.assertEqual(item["reasoning"], ["x"])
        self.assertEqual(item["actual_level"], 5)

        self.assertIsNone(build_predict_initial_item(None, prediction))
        self.assertIsNone(build_predict_initial_item(month_data, None))

    def test_order_results_by_month(self):
        months = ["202501", "202502", "202503"]
        result_map = {"202503": {"m": 3}, "202501": {"m": 1}}
        ordered = order_results_by_month(months, result_map)
        self.assertEqual(ordered, [{"m": 1}, {"m": 3}])

    def test_filter_months_present(self):
        months = ["202501", "202502", "202503"]
        filtered = filter_months_present(
            months,
            {"202501": 1, "202503": 1},
            {"202503": 1, "202501": 1, "202504": 1},
        )
        self.assertEqual(filtered, ["202501", "202503"])

    def test_pick_last_or_none(self):
        self.assertIsNone(pick_last_or_none([]))
        self.assertEqual(pick_last_or_none([1, 2, 3]), 3)

    def test_normalize_dict_result(self):
        self.assertEqual(normalize_dict_result(None), {})
        self.assertEqual(normalize_dict_result({"a": 1}), {"a": 1})

    def test_build_parallel_run_params(self):
        params = build_parallel_run_params(
            shop_name="A店",
            shop_id="330155",
            train_months=["202401"],
            predict_months=["202501"],
            skip_train=False,
            max_workers=4,
        )
        self.assertEqual(params["shop_name"], "A店")
        self.assertEqual(params["shop_id"], "330155")
        self.assertEqual(params["train_months"], ["202401"])
        self.assertEqual(params["predict_months"], ["202501"])
        self.assertEqual(params["skip_train"], False)
        self.assertEqual(params["max_workers"], 4)
        self.assertEqual(params["pipeline"], "parallel_train_reflect_seq_predict_parallel")

    def test_apply_pipeline_inputs(self):
        state = {"train_months": ["x"], "predict_months": ["y"]}
        apply_pipeline_inputs(
            state,
            train_months=["202401", "202402"],
            predict_months=["202501"],
            skip_train=False,
        )
        self.assertEqual(state["train_months"], ["202401", "202402"])
        self.assertEqual(state["predict_months"], ["202501"])

        state2 = {"train_months": ["x"], "predict_months": ["y"]}
        apply_pipeline_inputs(
            state2,
            train_months=["202401"],
            predict_months=None,
            skip_train=True,
        )
        self.assertEqual(state2["train_months"], [])
        self.assertEqual(state2["predict_months"], ["y"])


if __name__ == "__main__":
    unittest.main()
