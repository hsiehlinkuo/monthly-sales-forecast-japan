from typing import List

import numpy as np


LOCATION_TYPES = ["駅前", "商店街", "オフイス", "郊外", "住宅"]
LOCATION_MAP = {
    "Station Front": "駅前",
    "station": "駅前",
    "车站前": "駅前",
    "車站前": "駅前",
    "Shopping Street": "商店街",
    "shopping_street": "商店街",
    "商业": "商店街",
    "Office": "オフイス",
    "office": "オフイス",
    "Suburban": "郊外",
    "suburban": "郊外",
    "Residential": "住宅",
    "residential": "住宅",
    "駅前": "駅前",
    "商店街": "商店街",
    "オフイス": "オフイス",
    "オフィス": "オフイス",
    "郊外": "郊外",
    "住宅": "住宅",
}


def extract_poi_features(poi_counts: dict) -> List[float]:
    """
    提取POI特征（10维）。
    """
    features = [
        float(poi_counts.get("office", 0)),
        float(poi_counts.get("industrial_logistics", 0)),
        float(poi_counts.get("education_culture", 0)),
        float(poi_counts.get("tourism", 0)),
        float(poi_counts.get("retail_dining", 0)),
    ]
    while len(features) < 10:
        features.append(0.0)
    return features[:10]


def encode_location_type_onehot(location: str) -> List[float]:
    """
    One-Hot编码位置类型（5维）。
    """
    location_jp = LOCATION_MAP.get(location, None)
    encoding = [0.0] * len(LOCATION_TYPES)
    if location_jp and location_jp in LOCATION_TYPES:
        idx = LOCATION_TYPES.index(location_jp)
        encoding[idx] = 1.0
    return encoding


def extract_store_attributes(characteristics: dict) -> List[float]:
    """
    提取店铺属性特征（4维）+ 位置类型One-Hot（5维）= 9维。
    """
    complex_facilities = characteristics.get("complex_facilities", "No")
    parking = characteristics.get("parking", "No")
    storefront_area = characteristics.get("storefront_area", 0)
    rent = characteristics.get("rent", 0)
    store_location = characteristics.get("store_location", "other")

    complex_value = 1.0 if complex_facilities == "Yes" else 0.0
    parking_value = 1.0 if parking == "Yes" else 0.0
    attributes = [
        complex_value,
        parking_value,
        float(storefront_area) / 1000.0,
        float(rent) / 10000.0,
    ]
    return attributes + encode_location_type_onehot(store_location)


def build_full_query_vector(
    image_embedding: np.ndarray,
    poi_counts: dict,
    request_data: dict,
    image_weight: float,
    poi_weight: float,
    attr_weight: float,
) -> np.ndarray:
    """
    构建完整查询向量（531维 = 512 + 10 + 9）。
    """
    poi_features = extract_poi_features(poi_counts)
    store_attributes = extract_store_attributes(request_data)
    return compose_weighted_query_vector(
        image_embedding=image_embedding,
        poi_features=poi_features,
        store_attributes=store_attributes,
        image_weight=image_weight,
        poi_weight=poi_weight,
        attr_weight=attr_weight,
    )


def compose_weighted_query_vector(
    image_embedding: np.ndarray,
    poi_features: List[float],
    store_attributes: List[float],
    image_weight: float,
    poi_weight: float,
    attr_weight: float,
) -> np.ndarray:
    """
    基于预提取特征拼装查询向量（531维 = 512 + 10 + 9）。
    用于避免重复提取特征。
    """
    return np.concatenate(
        [
            image_embedding * image_weight,
            np.array(poi_features) * poi_weight,
            np.array(store_attributes) * attr_weight,
        ]
    )
