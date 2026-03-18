from typing import Any, Dict

from api.schemas.task2 import NewStoreRequest


STORE_LOCATION_MAP = {
    "住宅": "住宅",
    "郊外": "郊外",
    "商业": "商店街",
    "商業": "商店街",
    "商店街": "商店街",
    "车站前": "駅前",
    "車站前": "駅前",
    "駅前": "駅前",
    "Station Front": "駅前",
    "station front": "駅前",
    "Suburban": "郊外",
    "suburban": "郊外",
    "Residential": "住宅",
    "residential": "住宅",
    "Commercial": "商店街",
    "commercial": "商店街",
    "office": "オフイス",
    "オフィス": "オフイス",
    "オフイス": "オフイス",
}

STORE_TYPE_MAP = {
    "1": "Building",
    "2": "Roadside",
    "Building": "Building",
    "Roadside": "Roadside",
    "ビルイン": "Building",
    "ロードサイド": "Roadside",
}


def normalize_store_location(value: str) -> str:
    key = str(value).strip()
    return STORE_LOCATION_MAP.get(key, STORE_LOCATION_MAP.get(key.lower(), key))


def normalize_store_type(value: str) -> str:
    key = str(value).strip()
    return STORE_TYPE_MAP.get(key, STORE_TYPE_MAP.get(key.lower(), key))


def to_yes_no(value: str) -> str:
    normalized = str(value).strip()
    if normalized in {"有", "yes", "Yes", "YES", "true", "True", "1"}:
        return "Yes"
    if normalized in {"无", "無", "no", "No", "NO", "false", "False", "0"}:
        return "No"
    return "Yes" if normalized else "No"


def build_task2_backend_payload(request: NewStoreRequest) -> Dict[str, Any]:
    """
    将前端请求模型映射为任务2后端服务使用的标准结构。
    """
    return {
        "lat": request.latitude,
        "lon": request.longitude,
        "store_location": normalize_store_location(request.characteristics.storeLocation),
        "store_type": normalize_store_type(request.characteristics.storeType),
        "complex_facilities": to_yes_no(request.characteristics.complexFacilities),
        "parking": to_yes_no(request.characteristics.parkingAvailable),
        "storefront_area": request.characteristics.storefrontArea,
        "rent": request.characteristics.rent,
        "population": request.characteristics.population,
        "poi_counts": {
            "office": request.poiCounts.office,
            "industrial_logistics": request.poiCounts.industrialLogistics,
            "education_culture": request.poiCounts.educationCulture,
            "retail_dining": request.poiCounts.retailDining,
            "tourism": request.poiCounts.tourism,
        },
    }


# 向后兼容：保留旧私有函数名，避免历史代码引用时中断
def _to_yes_no(value: str) -> str:
    return to_yes_no(value)
