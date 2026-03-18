import unittest

import numpy as np

from task2_newstore_prediction.services.prediction_components.feature_builder import (
    build_full_query_vector,
    compose_weighted_query_vector,
    encode_location_type_onehot,
    extract_poi_features,
    extract_store_attributes,
)


class Task2FeatureBuilderTests(unittest.TestCase):
    def test_extract_poi_features_pads_to_10(self):
        features = extract_poi_features({"office": 1, "tourism": 2})
        self.assertEqual(len(features), 10)
        self.assertEqual(features[0], 1.0)
        self.assertEqual(features[3], 2.0)
        self.assertEqual(features[-1], 0.0)

    def test_encode_location_type_onehot(self):
        self.assertEqual(encode_location_type_onehot("商业"), [0.0, 1.0, 0.0, 0.0, 0.0])
        self.assertEqual(encode_location_type_onehot("車站前"), [1.0, 0.0, 0.0, 0.0, 0.0])
        self.assertEqual(encode_location_type_onehot("unknown"), [0.0, 0.0, 0.0, 0.0, 0.0])

    def test_extract_store_attributes_dimension(self):
        attrs = extract_store_attributes(
            {
                "complex_facilities": "Yes",
                "parking": "No",
                "storefront_area": 150,
                "rent": 500000,
                "store_location": "郊外",
            }
        )
        self.assertEqual(len(attrs), 9)
        self.assertEqual(attrs[0], 1.0)
        self.assertEqual(attrs[1], 0.0)
        # 郊外 one-hot 在第4位（索引3）
        self.assertEqual(attrs[4 + 3], 1.0)

    def test_build_full_query_vector_dimension(self):
        vector = build_full_query_vector(
            image_embedding=np.ones(512),
            poi_counts={"office": 3},
            request_data={
                "complex_facilities": "Yes",
                "parking": "Yes",
                "storefront_area": 100,
                "rent": 100000,
                "store_location": "住宅",
            },
            image_weight=0.75,
            poi_weight=1.35,
            attr_weight=1.25,
        )
        self.assertEqual(len(vector), 531)
        self.assertAlmostEqual(float(vector[0]), 0.75)

    def test_compose_weighted_query_vector_uses_precomputed_features(self):
        vector = compose_weighted_query_vector(
            image_embedding=np.ones(512),
            poi_features=[2.0] * 10,
            store_attributes=[3.0] * 9,
            image_weight=0.5,
            poi_weight=2.0,
            attr_weight=1.5,
        )
        self.assertEqual(len(vector), 531)
        self.assertAlmostEqual(float(vector[0]), 0.5)
        self.assertAlmostEqual(float(vector[512]), 4.0)
        self.assertAlmostEqual(float(vector[-1]), 4.5)


if __name__ == "__main__":
    unittest.main()
