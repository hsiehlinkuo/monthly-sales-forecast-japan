import unittest

from task1_monthly_prediction.run import parse_cli_args


class Task1RunCliTests(unittest.TestCase):
    def test_parse_cli_args_with_shop_id(self):
        args = parse_cli_args(["--shop-id", "330155"])
        self.assertEqual(args.shop_id, "330155")
        self.assertIsNone(args.shop)
        self.assertFalse(args.skip_train)
        self.assertFalse(args.sequential)
        self.assertEqual(args.workers, 4)

    def test_parse_cli_args_with_shop_and_flags(self):
        args = parse_cli_args(
            [
                "--shop",
                "蒲田店",
                "--skip-train",
                "--sequential",
                "--workers",
                "6",
                "--train-months",
                "202401",
                "202402",
                "--predict-months",
                "202501",
            ]
        )
        self.assertEqual(args.shop, "蒲田店")
        self.assertTrue(args.skip_train)
        self.assertTrue(args.sequential)
        self.assertEqual(args.workers, 6)
        self.assertEqual(args.train_months, ["202401", "202402"])
        self.assertEqual(args.predict_months, ["202501"])


if __name__ == "__main__":
    unittest.main()
