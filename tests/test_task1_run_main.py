import unittest
from unittest.mock import patch

from task1_monthly_prediction import run


class Task1RunMainTests(unittest.TestCase):
    def test_main_success_calls_report_generation(self):
        evaluation = {"shop_id": "330155", "shop_name": "蒲田店"}
        with patch(
            "task1_monthly_prediction.run.run_prediction",
            return_value=evaluation,
        ) as mock_run, patch(
            "task1_monthly_prediction.run.generate_annual_report",
            return_value="/tmp/report.json",
        ) as mock_report:
            run.main(["--shop-id", "330155"])

        mock_run.assert_called_once()
        mock_report.assert_called_once_with(evaluation, "蒲田店", "330155")

    def test_main_failure_exits_with_code_1(self):
        with patch(
            "task1_monthly_prediction.run.run_prediction",
            return_value=None,
        ):
            with self.assertRaises(SystemExit) as ctx:
                run.main(["--shop-id", "330155"])
        self.assertEqual(ctx.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
