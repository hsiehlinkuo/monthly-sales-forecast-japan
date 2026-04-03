from typing import Any, Dict, Optional

from api.schemas.task2 import NewStoreRequest


STORE_LOCATION_MAP = {
    "0": "オフイス",
    "1": "住宅",
    "2": "商店街",
    "3": "郊外",
    "4": "駅前",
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
    "Office": "オフイス",
    "オフィス": "オフイス",
    "オフイス": "オフイス",
}

STORE_TYPE_MAP = {
    "0": "Building",
    "1": "Building",
    "2": "Roadside",
    "Building": "Building",
    "Roadside": "Roadside",
    "building": "Building",
    "roadside": "Roadside",
    "ビルイン": "Building",
    "ロードサイド": "Roadside",
}

STORE_TYPE_JP_MAP = {
    "0": "ビルイン",
    "1": "ビルイン",
    "2": "ロードサイド",
    "Building": "ビルイン",
    "Roadside": "ロードサイド",
    "building": "ビルイン",
    "roadside": "ロードサイド",
    "ビルイン": "ビルイン",
    "ロードサイド": "ロードサイド",
}

POI_DETAIL_FIELDS = {
    "その他": "other",
    "スポーツ・レジャー": "sportsLeisure",
    "医療・福祉": "medicalWelfare",
    "娯楽・サービス": "entertainmentServices",
    "宗教・葬祭": "religionFuneral",
    "宿泊・観光業": "hotelTourism",
    "小売・販売業": "retailSales",
    "工芸・美術": "craftArt",
    "建設・建築業": "constructionArchitecture",
    "情報通信・IT": "informationTechnology",
    "教育・文化・研究": "educationCultureResearch",
    "環境・エネルギー": "environmentEnergy",
    "美容・ファッション": "beautyFashion",
    "行政・公共機関": "governmentPublic",
    "製造・加工業": "manufacturingProcessing",
    "農林水産業": "agricultureForestryFisheries",
    "運輸・物流業": "transportLogistics",
    "金融・保険・不動産": "financeRealEstate",
    "飲食・外食業": "foodService",
}


def _strip_text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _optional_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_yes_no_jp(value: Any) -> Optional[str]:
    normalized = _strip_text(value)
    if not normalized:
        return None
    if normalized in {"有", "yes", "Yes", "YES", "true", "True", "1"}:
        return "有"
    if normalized in {"无", "無", "no", "No", "NO", "false", "False", "0"}:
        return "無"
    return normalized


def _uses_vue_frontend_codes(store_location_value: Any) -> bool:
    return _strip_text(store_location_value) in {"0", "1", "2", "3", "4"}


def normalize_store_location(value: str) -> str:
    key = _strip_text(value)
    return STORE_LOCATION_MAP.get(key, STORE_LOCATION_MAP.get(key.lower(), key))


def normalize_store_type(value: str, *, prefer_vue_codes: bool = False) -> str:
    key = _strip_text(value)
    if prefer_vue_codes:
        if key == "0":
            return "Building"
        if key == "1":
            return "Roadside"
    return STORE_TYPE_MAP.get(key, STORE_TYPE_MAP.get(key.lower(), key))


def normalize_store_type_jp(value: Any, *, prefer_vue_codes: bool = False) -> Optional[str]:
    key = _strip_text(value)
    if not key:
        return None
    if prefer_vue_codes:
        if key == "0":
            return "ビルイン"
        if key == "1":
            return "ロードサイド"
    return STORE_TYPE_JP_MAP.get(key, STORE_TYPE_JP_MAP.get(key.lower(), key))


def _normalize_complex_facilities(value: Any, *, prefer_vue_codes: bool = False) -> Optional[str]:
    normalized = _strip_text(value)
    if not normalized:
        return None
    if prefer_vue_codes:
        return "無" if normalized == "142" else "有"
    return _normalize_yes_no_jp(normalized)


def _normalize_parking(value: Any, *, prefer_vue_codes: bool = False) -> Optional[str]:
    normalized = _strip_text(value)
    if not normalized:
        return None
    if prefer_vue_codes:
        if normalized == "0":
            return "有"
        if normalized == "1":
            return "無"
    return _normalize_yes_no_jp(normalized)


def to_yes_no(value: Any, *, prefer_vue_codes: bool = False, field: str = "generic") -> str:
    if field == "complexFacilities":
        normalized = _normalize_complex_facilities(value, prefer_vue_codes=prefer_vue_codes)
    elif field == "parkingAvailable":
        normalized = _normalize_parking(value, prefer_vue_codes=prefer_vue_codes)
    else:
        normalized = _normalize_yes_no_jp(value)
    return "Yes" if normalized == "有" else "No"


def _normalize_laundry(value: Any) -> Optional[str]:
    normalized = _strip_text(value)
    if not normalized:
        return None
    if normalized in {"0", "有", "yes", "Yes"}:
        return "有"
    if normalized in {"1", "无", "無", "no", "No"}:
        return "無"
    if normalized in {"2", "理容店学生服"}:
        return "理容店学生服"
    return normalized


def _normalize_hot_showcase(value: Any, *, prefer_vue_codes: bool = False) -> Optional[str]:
    normalized = _strip_text(value)
    if not normalized:
        return None
    if prefer_vue_codes:
        vue_map = {"2": "0", "0": "1", "1": "2"}
        return vue_map.get(normalized, normalized)
    if normalized in {"0", "1", "2"}:
        return normalized
    return normalized


def _build_detail_poi_counts(request: NewStoreRequest) -> Dict[str, Optional[float]]:
    detailed = {
        column: _optional_float(getattr(request.poiCounts, field_name))
        for column, field_name in POI_DETAIL_FIELDS.items()
    }

    if any(value not in {None, 0.0} for value in detailed.values()):
        return detailed

    # 旧版5类POI请求回退：细分类特征保持缺失，由RF流程使用训练集median填充。
    return {column: None for column in POI_DETAIL_FIELDS}


def _build_grouped_poi_counts(request: NewStoreRequest, detailed_poi: Dict[str, Optional[float]]) -> Dict[str, float]:
    if any(value not in {None, 0.0} for value in detailed_poi.values()):
        def total(*keys: str) -> float:
            return float(sum((detailed_poi.get(key) or 0.0) for key in keys))

        return {
            "office": total("その他", "情報通信・IT", "金融・保険・不動産", "行政・公共機関"),
            "industrial_logistics": total("建設・建築業", "製造・加工業", "農林水産業", "運輸・物流業", "環境・エネルギー"),
            "education_culture": total("教育・文化・研究", "工芸・美術", "医療・福祉"),
            "retail_dining": total("小売・販売業", "飲食・外食業", "美容・ファッション"),
            "tourism": total("宿泊・観光業", "娯楽・サービス", "スポーツ・レジャー", "宗教・葬祭"),
        }

    return {
        "office": float(request.poiCounts.office),
        "industrial_logistics": float(request.poiCounts.industrialLogistics),
        "education_culture": float(request.poiCounts.educationCulture),
        "retail_dining": float(request.poiCounts.retailDining),
        "tourism": float(request.poiCounts.tourism),
    }


def build_task2_backend_payload(request: NewStoreRequest) -> Dict[str, Any]:
    """
    将前端请求模型映射为任务2后端服务使用的标准结构。
    同时兼容旧版粗粒度字段与新版工程师提供的细粒度选店特征。
    """
    uses_vue_codes = _uses_vue_frontend_codes(request.characteristics.storeLocation)
    normalized_location = normalize_store_location(request.characteristics.storeLocation)
    detailed_poi = _build_detail_poi_counts(request)
    grouped_poi = _build_grouped_poi_counts(request, detailed_poi)

    selection_inputs = {
        "population": request.characteristics.population,
        "店舗間口幅": _optional_float(request.characteristics.frontageWidth),
        "ランドリー併設": _normalize_laundry(request.characteristics.laundryAttached),
        "複合施設": _normalize_complex_facilities(
            request.characteristics.complexFacilities,
            prefer_vue_codes=uses_vue_codes,
        ),
        "店舗立地": normalized_location,
        "店舗タイプ": normalize_store_type_jp(
            request.characteristics.storeType,
            prefer_vue_codes=uses_vue_codes,
        ),
        "駐車場有無": _normalize_parking(
            request.characteristics.parkingAvailable,
            prefer_vue_codes=uses_vue_codes,
        ),
        "ホットショーケース": _normalize_hot_showcase(
            request.characteristics.hotShowcase,
            prefer_vue_codes=uses_vue_codes,
        ),
        "店頭売り場面積": float(request.characteristics.storefrontArea),
        "建物面積１Ｆ": _optional_float(request.characteristics.buildingArea1F),
        "家賃（税抜）": float(request.characteristics.rent),
        "宅配時長": _optional_float(request.characteristics.deliveryTime),
        "営業時長": _optional_float(request.characteristics.businessHours),
        **detailed_poi,
    }

    return {
        "lat": request.latitude,
        "lon": request.longitude,
        "store_location": normalized_location,
        "store_type": normalize_store_type(
            request.characteristics.storeType,
            prefer_vue_codes=uses_vue_codes,
        ),
        "complex_facilities": to_yes_no(
            request.characteristics.complexFacilities,
            prefer_vue_codes=uses_vue_codes,
            field="complexFacilities",
        ),
        "parking": to_yes_no(
            request.characteristics.parkingAvailable,
            prefer_vue_codes=uses_vue_codes,
            field="parkingAvailable",
        ),
        "storefront_area": request.characteristics.storefrontArea,
        "rent": request.characteristics.rent,
        "population": request.characteristics.population,
        "poi_counts": grouped_poi,
        "selection_inputs": selection_inputs,
    }


# 向后兼容：保留旧私有函数名，避免历史代码引用时中断
def _to_yes_no(value: str) -> str:
    return to_yes_no(value)
