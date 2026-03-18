import unittest
from unittest.mock import patch

from task1_monthly_prediction import state


class Task1StateTests(unittest.TestCase):
    def test_create_initial_state_copies_month_lists(self):
        train_months = ["202401", "202402"]
        predict_months = ["202501", "202502"]
        with patch.object(state, "TRAIN_MONTHS", train_months), patch.object(
            state, "PREDICT_MONTHS", predict_months
        ):
            initial = state.create_initial_state(shop_name="A店", shop_id="330155")

            self.assertEqual(initial["shop_name"], "A店")
            self.assertEqual(initial["shop_id"], "330155")
            self.assertEqual(initial["train_months"], ["202401", "202402"])
            self.assertEqual(initial["predict_months"], ["202501", "202502"])

            initial["train_months"].append("202403")
            initial["predict_months"].append("202503")

            self.assertEqual(train_months, ["202401", "202402"])
            self.assertEqual(predict_months, ["202501", "202502"])


if __name__ == "__main__":
    unittest.main()
