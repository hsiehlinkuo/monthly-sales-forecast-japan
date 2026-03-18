import unittest

from task2_newstore_prediction.utils.converter import (
    convert_frontend_to_backend,
    validate_frontend_data,
)


class Task2ConverterTests(unittest.TestCase):
    def test_convert_frontend_to_backend_maps_fields(self):
        frontend_data = {
            "latitude": 35.6,
            "longitude": 139.6,
            "characteristics": {
                "population": 12345,
                "storeLocation": "Station Front",
                "storeType": "2",
                "complexFacilities": "有",
                "parkingAvailable": "0",
                "storefrontArea": 88,
                "rent": 456000,
            },
            "poiCounts": {
                "office": 1,
                "industrialLogistics": 2,
                "educationCulture": 3,
                "tourism": 4,
                "retailDining": 5,
            },
        }

        payload = convert_frontend_to_backend(frontend_data)
        self.assertEqual(payload["lat"], 35.6)
        self.assertEqual(payload["lon"], 139.6)
        self.assertEqual(payload["store_location"], "駅前")
        self.assertEqual(payload["store_type"], "Roadside")
        self.assertEqual(payload["complex_facilities"], "Yes")
        self.assertEqual(payload["parking"], "No")
        self.assertEqual(payload["poi_counts"]["industrial_logistics"], 2)
        self.assertEqual(payload["poi_counts"]["retail_dining"], 5)

    def test_validate_frontend_data_reports_missing_core_fields(self):
        valid, message = validate_frontend_data({"latitude": 1.0})
        self.assertFalse(valid)
        self.assertIn("缺少经纬度信息", message)


if __name__ == "__main__":
    unittest.main()

