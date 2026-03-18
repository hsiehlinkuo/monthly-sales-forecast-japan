import unittest

from task1_monthly_prediction.graph_components import (
    build_phase_switch_update,
    build_saved_initial_prediction_state,
    describe_after_increment,
    route_after_check_data,
    route_after_increment,
    route_after_predict,
    route_should_continue_predicting,
    route_should_continue_training,
)


class Task1GraphComponentsTests(unittest.TestCase):
    def test_route_after_check_data(self):
        self.assertEqual(route_after_check_data({"error": "x"}), "evaluate")
        self.assertEqual(route_after_check_data({}), "prepare_data")

    def test_route_after_predict(self):
        self.assertEqual(route_after_predict({"current_phase": "train"}), "reflect")
        self.assertEqual(route_after_predict({"current_phase": "predict"}), "save_initial_prediction")

    def test_training_and_predicting_routes(self):
        self.assertEqual(
            route_should_continue_training({"current_month_index": 0, "train_months": ["202401"]}),
            "load_month",
        )
        self.assertEqual(
            route_should_continue_training({"current_month_index": 1, "train_months": ["202401"]}),
            "switch_to_predict",
        )
        self.assertEqual(
            route_should_continue_training({"error": "x", "current_month_index": 0, "train_months": ["202401"]}),
            "switch_to_predict",
        )

        self.assertEqual(
            route_should_continue_predicting({"current_month_index": 0, "predict_months": ["202501"]}),
            "load_month",
        )
        self.assertEqual(
            route_should_continue_predicting({"current_month_index": 1, "predict_months": ["202501"]}),
            "evaluate",
        )
        self.assertEqual(
            route_should_continue_predicting({"error": "x", "current_month_index": 0, "predict_months": ["202501"]}),
            "evaluate",
        )

    def test_route_after_increment(self):
        self.assertEqual(
            route_after_increment({"current_phase": "train", "current_month_index": 0, "train_months": ["202401"]}),
            "load_month",
        )
        self.assertEqual(
            route_after_increment({"current_phase": "train", "current_month_index": 1, "train_months": ["202401"]}),
            "switch_to_predict",
        )
        self.assertEqual(
            route_after_increment({"current_phase": "predict", "current_month_index": 1, "predict_months": ["202501"]}),
            "evaluate",
        )

    def test_build_phase_switch_update(self):
        update = build_phase_switch_update()
        self.assertEqual(update["current_phase"], "predict")
        self.assertEqual(update["current_month_index"], 0)

    def test_build_saved_initial_prediction_state(self):
        state = {
            "current_prediction": {"predicted_level": 8, "reasoning": ["x"], "next_month": "202502"},
            "current_month_data": {"month": "202501", "actual_level": 7},
            "predict_results_initial": [{"month": "202412"}],
        }
        update = build_saved_initial_prediction_state(state)
        self.assertEqual(len(update["predict_results_initial"]), 2)
        self.assertEqual(update["predict_results_initial"][-1]["month"], "202501")
        self.assertEqual(update["predict_results_initial"][-1]["predicted_level"], 8)

        self.assertEqual(build_saved_initial_prediction_state({"current_prediction": None, "current_month_data": None}), {})

    def test_describe_after_increment(self):
        self.assertEqual(describe_after_increment("train", "load_month", 3), "继续训练")
        self.assertEqual(describe_after_increment("train", "switch_to_predict", 3), "训练完成，切换到预测")
        self.assertEqual(describe_after_increment("predict", "load_month", 3), "继续预测")
        self.assertEqual(describe_after_increment("predict", "evaluate", 3), "预测完成，开始评估")


if __name__ == "__main__":
    unittest.main()
