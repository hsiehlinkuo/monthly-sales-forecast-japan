import unittest

from api.models import Metrics, NewStorePredictionAPIResponse, NewStoreRequest, SimilarStoreAPI


class ModelsCompatibilityTests(unittest.TestCase):
    def test_legacy_models_import_path_still_works(self):
        req = NewStoreRequest(
            latitude=35.0,
            longitude=139.0,
            characteristics={
                "population": 1000,
                "storeLocation": "住宅",
                "storeType": "1",
                "complexFacilities": "有",
                "parkingAvailable": "有",
                "storefrontArea": 80,
                "rent": 200000,
            },
            poiCounts={},
        )
        self.assertEqual(req.characteristics.population, 1000)
        self.assertEqual(req.poiCounts.office, 0)

    def test_task2_response_schema_from_legacy_import(self):
        resp = NewStorePredictionAPIResponse(
            storeId="NS_1",
            storeName="NS_1",
            generatedAt="2026-01-01T00:00:00",
            similar_stores=[
                SimilarStoreAPI(
                    store_id="330155",
                    store_name="蒲田店",
                    latitude=35.556538,
                    longitude=139.651388,
                    avg_sales=6900000.0,
                    predicted_sales=7000000.0,
                )
            ],
            top1_prediction=7000000.0,
            top2_avg=6800000.0,
            top3_avg=6700000.0,
            top4_avg=6600000.0,
            top5_avg=6500000.0,
        )
        self.assertEqual(resp.storeId, "NS_1")
        self.assertEqual(resp.generatedAt, "2026-01-01T00:00:00")
        self.assertEqual(resp.similar_stores[0].store_id, "330155")
        self.assertGreater(resp.top1_prediction, 0)

    def test_task1_schema_from_legacy_import(self):
        metrics = Metrics(count=12, qwk=0.81, accuracy=0.75, mae=0.2, mape=0.1, wmape=0.12)
        self.assertEqual(metrics.count, 12)
        self.assertAlmostEqual(metrics.qwk, 0.81)


if __name__ == "__main__":
    unittest.main()
