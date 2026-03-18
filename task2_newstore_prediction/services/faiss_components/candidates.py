from typing import Any, Dict, List, Optional, Set

import pandas as pd

from .normalization import normalize_store_location, safe_float


def candidate_store_ids_for_location(
    metadata: pd.DataFrame, store_location: Optional[str]
) -> Optional[Set[str]]:
    """
    根据店舗立地筛选候选店铺ID集合。
    返回 None 表示不过滤（全量候选）。
    """
    if not store_location or "store_location" not in metadata.columns:
        return None
    normalized_location = normalize_store_location(store_location)
    candidate_mask = metadata["store_location"] == normalized_location
    ids = set(metadata[candidate_mask]["store_id"].astype(str))
    return ids or None


def candidate_rows_for_location(
    metadata: pd.DataFrame, store_location: str, limit: int
) -> List[Dict[str, Any]]:
    """
    根据店舗立地返回候选店铺明细列表。
    """
    if "store_location" not in metadata.columns:
        raise ValueError("metadata中缺少 store_location 列，无法筛选候选店铺")

    normalized_location = normalize_store_location(store_location)
    filtered = metadata[metadata["store_location"] == normalized_location].copy()
    if "store_id" in filtered.columns:
        filtered = filtered.sort_values(by="store_id")
    filtered = filtered.head(limit)

    rows: List[Dict[str, Any]] = []
    for _, row in filtered.iterrows():
        rows.append(
            {
                "store_id": str(row.get("store_id", "")),
                "store_name": str(row.get("store_name", "")),
                "store_location": str(row.get("store_location", "")),
                "store_type": str(row.get("store_type", "")),
                "avg_sales": safe_float(row.get("avg_sales"), 0.0),
                "latitude": safe_float(row.get("latitude", row.get("lat")), 0.0),
                "longitude": safe_float(row.get("longitude", row.get("lon")), 0.0),
            }
        )
    return rows

