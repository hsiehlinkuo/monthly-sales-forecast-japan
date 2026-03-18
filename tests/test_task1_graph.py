import unittest

from task1_monthly_prediction.graph import (
    increment_month_index,
    save_initial_prediction,
    should_continue_predicting,
    should_continue_training,
    switch_to_predict_phase,
)


class Task1GraphTests(unittest.TestCase):
    def test_should_continue_helpers(self):
        self.assertEqual(
            should_continue_training({"current_month_index": 0, "train_months": ["202401"]}),
            "load_month",
        )
        self.assertEqual(
            should_continue_training({"current_month_index": 1, "train_months": ["202401"]}),
            "switch_to_predict",
        )
        self.assertEqual(
            should_continue_predicting({"current_month_index": 0, "predict_months": ["202501"]}),
            "load_month",
        )
        self.assertEqual(
            should_continue_predicting({"current_month_index": 1, "predict_months": ["202501"]}),
            "evaluate",
        )

    def test_increment_and_switch(self):
        self.assertEqual(increment_month_index({"current_month_index": 2})["current_month_index"], 3)
        switched = switch_to_predict_phase({})
        self.assertEqual(switched["current_phase"], "predict")
        self.assertEqual(switched["current_month_index"], 0)

    def test_save_initial_prediction(self):
        state = {
            "current_prediction": {"predicted_level": 6, "next_month": "202502", "reasoning": ["x"]},
            "current_month_data": {"month": "202501", "actual_level": 7},
            "predict_results_initial": [],
        }
        update = save_initial_prediction(state)
        self.assertEqual(len(update["predict_results_initial"]), 1)
        self.assertEqual(update["predict_results_initial"][0]["month"], "202501")
        self.assertEqual(update["predict_results_initial"][0]["predicted_level"], 6)


if __name__ == "__main__":
    unittest.main()
