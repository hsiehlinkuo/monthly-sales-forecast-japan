import unittest

from task1_monthly_prediction.nodes.data_check_file_components import (
    collect_months_from_stems,
    extract_promotion_month_from_stem,
    extract_sales_month_from_stem,
)


class Task1DataCheckFileComponentsTests(unittest.TestCase):
    def test_extract_sales_month_from_stem(self):
        self.assertEqual(extract_sales_month_from_stem("330155_202204"), "202204")
        self.assertEqual(extract_sales_month_from_stem("330155_202204_extra"), "202204")
        self.assertIsNone(extract_sales_month_from_stem("330155_x"))
        self.assertIsNone(extract_sales_month_from_stem("invalid"))

    def test_extract_promotion_month_from_stem(self):
        self.assertEqual(extract_promotion_month_from_stem("330155_202204_promotion"), "202204")
        self.assertIsNone(extract_promotion_month_from_stem("330155_2022_promotion"))
        self.assertIsNone(extract_promotion_month_from_stem("invalid"))

    def test_collect_months_from_stems_sorted(self):
        stems = [
            "330155_202403",
            "330155_202401",
            "330155_x",
            "330155_202402",
        ]
        months = collect_months_from_stems(stems, extractor=extract_sales_month_from_stem)
        self.assertEqual(months, ["202401", "202402", "202403"])


if __name__ == "__main__":
    unittest.main()
