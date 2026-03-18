from typing import Any

from api.mappers.task2_request_mapper import (
    normalize_store_location as _normalize_store_location_mapper,
    normalize_store_type as _normalize_store_type_mapper,
)

def normalize_store_location(location: str) -> str:
    if not location:
        return ""
    return _normalize_store_location_mapper(location)


def normalize_store_type(value: str) -> str:
    if not value:
        return ""
    return _normalize_store_type_mapper(value)


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default
