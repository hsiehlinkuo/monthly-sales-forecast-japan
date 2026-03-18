import math
from typing import Optional

import numpy as np

from ...models.store import SimilarStore
from .normalization import normalize_store_type, safe_float


def structured_score(store_info, query_context: dict) -> float:
    """
    基于结构化字段的重排分数（0-1）。
    """
    q_pop = safe_float(query_context.get("population"), 0.0)
    s_pop = safe_float(store_info.get("population"), 0.0)
    if q_pop > 0 and s_pop > 0:
        pop_delta = abs(math.log1p(q_pop) - math.log1p(s_pop))
        pop_score = math.exp(-pop_delta)
    else:
        pop_score = 0.5

    q_type = normalize_store_type(str(query_context.get("store_type", "")))
    s_type = normalize_store_type(str(store_info.get("store_type", "")))
    if q_type and s_type:
        type_score = 1.0 if q_type == s_type else 0.0
    else:
        type_score = 0.5

    q_poi = np.array(
        [
            safe_float(query_context.get("poi_counts", {}).get("office"), 0.0),
            safe_float(query_context.get("poi_counts", {}).get("industrial_logistics"), 0.0),
            safe_float(query_context.get("poi_counts", {}).get("education_culture"), 0.0),
            safe_float(query_context.get("poi_counts", {}).get("retail_dining"), 0.0),
            safe_float(query_context.get("poi_counts", {}).get("tourism"), 0.0),
        ],
        dtype=float,
    )
    s_poi = np.array(
        [
            safe_float(store_info.get("poi_office"), 0.0),
            safe_float(store_info.get("poi_industrial"), 0.0),
            safe_float(store_info.get("poi_education"), 0.0),
            safe_float(store_info.get("poi_retail", store_info.get("poi_commercial")), 0.0),
            safe_float(store_info.get("poi_tourism"), 0.0),
        ],
        dtype=float,
    )

    qn = np.linalg.norm(q_poi)
    sn = np.linalg.norm(s_poi)
    if qn > 0 and sn > 0:
        poi_score = float(np.dot(q_poi, s_poi) / (qn * sn))
        poi_score = max(0.0, min(1.0, poi_score))
    else:
        poi_score = 0.5

    return 0.30 * pop_score + 0.35 * type_score + 0.35 * poi_score


def build_similar_store(
    store_info,
    base_similarity: float,
    query_context: Optional[dict] = None,
    cosine_weight: float = 0.78,
    structured_weight: float = 0.22,
) -> SimilarStore:
    """
    从metadata记录构建 SimilarStore，并按需应用结构化重排分数。
    """
    similar_store = SimilarStore(
        store_id=str(store_info["store_id"]),
        store_name=store_info["store_name"],
        similarity_score=float(max(0.0, base_similarity)),
        avg_sales=float(store_info["avg_sales"]),
        satellite_image_path=store_info["satellite_image_path"],
        latitude=float(store_info.get("latitude", store_info.get("lat", 0.0))),
        longitude=float(store_info.get("longitude", store_info.get("lon", 0.0))),
        population=int(store_info.get("population", 0)),
        store_location=str(store_info.get("store_location", "unknown")),
        store_type=str(store_info.get("store_type", "unknown")),
        complex_facilities=str(store_info.get("complex_facilities", "No")),
        parking=str(store_info.get("parking", "No")),
        storefront_area=float(store_info.get("storefront_area", 0)),
        rent=float(store_info.get("rent", 0)),
        poi_office=int(store_info.get("poi_office", 0)),
        poi_industrial=int(store_info.get("poi_industrial", 0)),
        poi_education=int(store_info.get("poi_education", 0)),
        poi_retail=int(store_info.get("poi_retail", store_info.get("poi_commercial", 0))),
        poi_tourism=int(store_info.get("poi_tourism", 0)),
    )
    if query_context:
        structured = structured_score(store_info, query_context)
        similar_store.similarity_score = float(
            cosine_weight * similar_store.similarity_score + structured_weight * structured
        )
    return similar_store

