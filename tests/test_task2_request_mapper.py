import unittest

from api.mappers.task2_request_mapper import (
    build_task2_backend_payload,
    normalize_store_location,
    normalize_store_type,
)
from api.models import NewStoreRequest


class Task2RequestMapperTests(unittest.TestCase):
    def test_normalize_store_location(self):
        cases = {
            "0": "オフイス",
            "1": "住宅",
            "2": "商店街",
            "3": "郊外",
            "4": "駅前",
            "商业": "商店街",
            "商業": "商店街",
            "车站前": "駅前",
            "Station Front": "駅前",
            "station front": "駅前",
            "Residential": "住宅",
            "commercial": "商店街",
            "office": "オフイス",
            "unknown-location": "unknown-location",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_store_location(raw), expected)

    def test_normalize_store_type(self):
        cases = {
            "0": "Building",
            "1": "Building",
            "2": "Roadside",
            "ビルイン": "Building",
            "Roadside": "Roadside",
            "unknown-type": "unknown-type",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_store_type(raw), expected)

    def test_build_backend_payload(self):
        req = NewStoreRequest(
            latitude=35.6762,
            longitude=139.6503,
            characteristics={
                "population": 50000,
                "storeLocation": "商业",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "无",
                "storefrontArea": 150,
                "rent": 500000,
            },
            poiCounts={
                "office": 25,
                "industrialLogistics": 8,
                "educationCulture": 12,
                "tourism": 5,
                "retailDining": 45,
            },
        )

        payload = build_task2_backend_payload(req)
        self.assertEqual(payload["lat"], 35.6762)
        self.assertEqual(payload["lon"], 139.6503)
        self.assertEqual(payload["store_location"], "商店街")
        self.assertEqual(payload["store_type"], "Building")
        self.assertEqual(payload["complex_facilities"], "Yes")
        self.assertEqual(payload["parking"], "No")
        self.assertEqual(payload["population"], 50000)
        self.assertEqual(payload["poi_counts"]["retail_dining"], 45)
        self.assertEqual(payload["poi_counts"]["industrial_logistics"], 8)

    def test_build_backend_payload_accepts_vue_form_codes(self):
        req = NewStoreRequest(
            latitude=36.186652561596524,
            longitude=138.18603515625003,
            characteristics={
                "population": 1,
                "storeLocation": "1",
                "storeType": "0",
                "complexFacilities": "143",
                "parkingAvailable": "0",
                "storefrontArea": 1,
                "rent": 2,
                "frontageWidth": 2,
                "buildingArea1F": 11,
                "deliveryTime": 11,
                "businessHours": 0,
                "laundryAttached": "0",
                "hotShowcase": "0",
            },
            poiCounts={
                "other": 1,
                "sportsLeisure": 1,
                "educationCultureResearch": 1,
            },
        )

        payload = build_task2_backend_payload(req)
        self.assertEqual(payload["store_location"], "住宅")
        self.assertEqual(payload["store_type"], "Building")
        self.assertEqual(payload["complex_facilities"], "Yes")
        self.assertEqual(payload["parking"], "Yes")
        self.assertEqual(payload["selection_inputs"]["複合施設"], "有")
        self.assertEqual(payload["selection_inputs"]["駐車場有無"], "有")
        self.assertEqual(payload["selection_inputs"]["店舗タイプ"], "ビルイン")
        self.assertEqual(payload["selection_inputs"]["ホットショーケース"], "1")
        self.assertEqual(payload["selection_inputs"]["ランドリー併設"], "有")

    def test_build_backend_payload_yes_no_compat(self):
        req = NewStoreRequest(
            latitude=35.0,
            longitude=139.0,
            characteristics={
                "population": 1000,
                "storeLocation": "office",
                "storeType": "2",
                "complexFacilities": "yes",
                "parkingAvailable": "0",
                "storefrontArea": 80,
                "rent": 100000,
            },
            poiCounts={},
        )

        payload = build_task2_backend_payload(req)
        self.assertEqual(payload["store_location"], "オフイス")
        self.assertEqual(payload["store_type"], "Roadside")
        self.assertEqual(payload["complex_facilities"], "Yes")
        self.assertEqual(payload["parking"], "No")


if __name__ == "__main__":
    unittest.main()
