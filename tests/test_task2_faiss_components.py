import unittest

import pandas as pd

from task2_newstore_prediction.services.faiss_components import (
    build_similar_store,
    candidate_rows_for_location,
    candidate_store_ids_for_location,
    normalize_store_location,
    normalize_store_type,
    safe_float,
    structured_score,
)


class Task2FaissComponentsTests(unittest.TestCase):
    def test_normalization_and_safe_float(self):
        self.assertEqual(normalize_store_location("车站前"), "駅前")
        self.assertEqual(normalize_store_location("Station Front"), "駅前")
        self.assertEqual(normalize_store_location("commercial"), "商店街")
        self.assertEqual(normalize_store_location("office"), "オフイス")
        self.assertEqual(normalize_store_type("1"), "Building")
        self.assertEqual(normalize_store_type("ロードサイド"), "Roadside")
        self.assertEqual(safe_float(None, 1.2), 1.2)
        self.assertEqual(safe_float("bad", 3.4), 3.4)

    def test_candidate_store_ids_for_location(self):
        metadata = pd.DataFrame(
            [
                {"store_id": "s1", "store_location": "駅前"},
                {"store_id": "s2", "store_location": "商店街"},
                {"store_id": "s3", "store_location": "駅前"},
            ]
        )
        ids = candidate_store_ids_for_location(metadata, "车站前")
        self.assertEqual(ids, {"s1", "s3"})

        no_match_ids = candidate_store_ids_for_location(metadata, "不存在")
        self.assertIsNone(no_match_ids)

        metadata_no_col = pd.DataFrame([{"store_id": "s1"}])
        self.assertIsNone(candidate_store_ids_for_location(metadata_no_col, "駅前"))

    def test_candidate_rows_for_location(self):
        metadata = pd.DataFrame(
            [
                {
                    "store_id": "2",
                    "store_name": "B",
                    "store_location": "商店街",
                    "store_type": "Building",
                    "avg_sales": "200",
                    "lat": 35.2,
                    "lon": 139.2,
                },
                {
                    "store_id": "1",
                    "store_name": "A",
                    "store_location": "商店街",
                    "store_type": "Roadside",
                    "avg_sales": 100,
                    "latitude": 35.1,
                    "longitude": 139.1,
                },
            ]
        )

        rows = candidate_rows_for_location(metadata, "商业", limit=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["store_id"], "1")
        self.assertEqual(rows[0]["store_name"], "A")
        self.assertEqual(rows[0]["avg_sales"], 100.0)

    def test_structured_score_and_build_similar_store(self):
        query_context = {
            "population": 10000,
            "store_type": "1",
            "poi_counts": {
                "office": 10,
                "industrial_logistics": 5,
                "education_culture": 4,
                "retail_dining": 7,
                "tourism": 2,
            },
        }

        good_store = {
            "store_id": "s1",
            "store_name": "Good",
            "avg_sales": 1000,
            "satellite_image_path": "x.png",
            "population": 11000,
            "store_type": "Building",
            "store_location": "駅前",
            "complex_facilities": "Yes",
            "parking": "Yes",
            "storefront_area": 100,
            "rent": 200000,
            "poi_office": 10,
            "poi_industrial": 5,
            "poi_education": 4,
            "poi_retail": 7,
            "poi_tourism": 2,
            "latitude": 35.0,
            "longitude": 139.0,
        }
        bad_store = {
            **good_store,
            "store_id": "s2",
            "store_name": "Bad",
            "population": 1000000,
            "store_type": "Roadside",
            "poi_office": 0,
            "poi_industrial": 0,
            "poi_education": 0,
            "poi_retail": 0,
            "poi_tourism": 0,
        }

        good_score = structured_score(good_store, query_context)
        bad_score = structured_score(bad_store, query_context)
        self.assertGreater(good_score, bad_score)
        self.assertGreaterEqual(good_score, 0.0)
        self.assertLessEqual(good_score, 1.0)

        built = build_similar_store(good_store, base_similarity=0.8, query_context=query_context)
        self.assertEqual(built.store_id, "s1")
        self.assertGreaterEqual(built.similarity_score, 0.0)
        self.assertLessEqual(built.similarity_score, 1.0)


if __name__ == "__main__":
    unittest.main()
