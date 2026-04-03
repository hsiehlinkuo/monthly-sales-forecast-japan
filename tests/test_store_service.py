import unittest
from unittest.mock import patch

from api.service_layer import store_service


class _Availability:
    def __init__(self, has_satellite: bool, has_traffic: bool, has_promotion: bool):
        self.has_satellite = has_satellite
        self.has_traffic = has_traffic
        self.has_promotion = has_promotion


class StoreServiceTests(unittest.TestCase):
    def test_get_store_by_id_includes_capabilities_and_available_input_codes(self):
        fake_shop_info = {
            "330155": {
                "storeId": "330155",
                "storeName": "山陽下市店",
                "latitude": 35.0,
                "longitude": 139.0,
                "address": None,
                "prefecture": None,
                "city": None,
            }
        }
        with patch.object(store_service, "load_shop_info", return_value=fake_shop_info), patch.object(
            store_service.MonthlyFeatureStore,
            "get_shop_availability",
            return_value=_Availability(True, True, False),
        ):
            store = store_service.get_store_by_id("330155")

        self.assertIsNotNone(store)
        self.assertTrue(store.hasSatellite)
        self.assertTrue(store.hasTraffic)
        self.assertFalse(store.hasPromotion)
        self.assertEqual(store.availableInputCodes, ["11", "12", "22", "42"])

    def test_get_store_by_id_falls_back_when_capability_lookup_fails(self):
        fake_shop_info = {
            "330155": {
                "storeId": "330155",
                "storeName": "山陽下市店",
                "latitude": 35.0,
                "longitude": 139.0,
                "address": None,
                "prefecture": None,
                "city": None,
            }
        }
        with patch.object(store_service, "load_shop_info", return_value=fake_shop_info), patch.object(
            store_service.MonthlyFeatureStore,
            "get_shop_availability",
            side_effect=RuntimeError("boom"),
        ):
            store = store_service.get_store_by_id("330155")

        self.assertIsNotNone(store)
        self.assertFalse(store.hasSatellite)
        self.assertFalse(store.hasTraffic)
        self.assertFalse(store.hasPromotion)
        self.assertEqual(store.availableInputCodes, ["11", "12"])


if __name__ == "__main__":
    unittest.main()
