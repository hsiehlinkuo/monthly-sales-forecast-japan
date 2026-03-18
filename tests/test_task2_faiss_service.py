import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from task2_newstore_prediction.services.faiss_service import FAISSVectorService


class _FakeIndex:
    def __init__(self, similarities, indices):
        self._similarities = np.array([similarities], dtype="float32")
        self._indices = np.array([indices], dtype="int64")

    def search(self, _query, k):
        return self._similarities[:, :k], self._indices[:, :k]


class Task2FaissServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.service = FAISSVectorService(
            index_path=f"{self.tmpdir.name}/missing.faiss",
            metadata_path=f"{self.tmpdir.name}/missing.csv",
        )
        self.service.metadata = pd.DataFrame(
            [
                {
                    "store_id": "A",
                    "store_name": "A店",
                    "avg_sales": 100.0,
                    "satellite_image_path": "a.png",
                    "store_location": "駅前",
                    "store_type": "Building",
                    "population": 1000,
                    "complex_facilities": "Yes",
                    "parking": "Yes",
                    "storefront_area": 80,
                    "rent": 100000,
                    "poi_office": 1,
                    "poi_industrial": 1,
                    "poi_education": 1,
                    "poi_retail": 1,
                    "poi_tourism": 1,
                    "latitude": 35.1,
                    "longitude": 139.1,
                },
                {
                    "store_id": "B",
                    "store_name": "B店",
                    "avg_sales": 200.0,
                    "satellite_image_path": "b.png",
                    "store_location": "商店街",
                    "store_type": "Roadside",
                    "population": 2000,
                    "complex_facilities": "No",
                    "parking": "No",
                    "storefront_area": 100,
                    "rent": 200000,
                    "poi_office": 2,
                    "poi_industrial": 2,
                    "poi_education": 2,
                    "poi_retail": 2,
                    "poi_tourism": 2,
                    "latitude": 35.2,
                    "longitude": 139.2,
                },
                {
                    "store_id": "C",
                    "store_name": "C店",
                    "avg_sales": 300.0,
                    "satellite_image_path": "c.png",
                    "store_location": "駅前",
                    "store_type": "Building",
                    "population": 3000,
                    "complex_facilities": "Yes",
                    "parking": "No",
                    "storefront_area": 120,
                    "rent": 300000,
                    "poi_office": 3,
                    "poi_industrial": 3,
                    "poi_education": 3,
                    "poi_retail": 3,
                    "poi_tourism": 3,
                    "latitude": 35.3,
                    "longitude": 139.3,
                },
            ]
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_search_similar_stores_filters_by_location(self):
        # 返回顺序: B(0.98), A(0.88), C(0.75)
        self.service.index = _FakeIndex([0.98, 0.88, 0.75], [1, 0, 2])

        stores = self.service.search_similar_stores(
            query_vector=np.array([1.0, 2.0, 3.0]),
            store_location="車站前",
            k=2,
            query_context=None,
        )
        self.assertEqual([s.store_id for s in stores], ["A", "C"])
        self.assertEqual(len(stores), 2)

    def test_search_similar_stores_fallback_to_all_when_no_candidates(self):
        self.service.index = _FakeIndex([0.98, 0.88, 0.75], [1, 0, 2])

        stores = self.service.search_similar_stores(
            query_vector=np.array([1.0, 1.0, 1.0]),
            store_location="不存在位置",
            k=2,
            query_context=None,
        )
        self.assertEqual(len(stores), 2)
        self.assertEqual(stores[0].store_id, "B")

    def test_get_candidate_stores_normalizes_location(self):
        rows = self.service.get_candidate_stores("商业", limit=10)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["store_id"], "B")

    def test_get_candidate_stores_backfills_coordinates_from_traffic_csv(self):
        metadata_path = f"{self.tmpdir.name}/metadata.csv"
        traffic_path = f"{self.tmpdir.name}/traffic.csv"
        pd.DataFrame(
            [
                {
                    "store_id": "1001",
                    "store_name": "店1",
                    "avg_sales": 100.0,
                    "satellite_image_path": "a.png",
                    "store_location": "商店街",
                    "store_type": "Building",
                }
            ]
        ).to_csv(metadata_path, index=False)
        pd.DataFrame(
            [
                {"store_CD": 1001, "lat": 35.1234, "lon": 139.5678},
                {"store_CD": 1002, "lat": 36.0000, "lon": 140.0000},
            ]
        ).to_csv(traffic_path, index=False)

        service = FAISSVectorService(
            index_path=f"{self.tmpdir.name}/missing-index.faiss",
            metadata_path=metadata_path,
        )

        with patch.dict("os.environ", {"TASK2_COORDINATE_LOOKUP_PATH": traffic_path}, clear=False):
            rows = service.get_candidate_stores("商业", limit=10)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["store_id"], "1001")
        self.assertAlmostEqual(rows[0]["latitude"], 35.1234, places=4)
        self.assertAlmostEqual(rows[0]["longitude"], 139.5678, places=4)


if __name__ == "__main__":
    unittest.main()
