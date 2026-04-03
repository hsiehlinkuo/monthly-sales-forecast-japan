from typing import List, Optional

import pandas as pd

from api.logger import log_error
from api.schemas import Store

from .runtime import DATA_ROOT

try:
    from task1_monthly_prediction.utils.monthly_feature_store import MonthlyFeatureStore
except ImportError:  # pragma: no cover - 保持服务启动韧性
    MonthlyFeatureStore = None


DEFAULT_SHOPS = {
    "330155": {
        "storeId": "330155",
        "storeName": "山陽下市店",
        "latitude": 35.556538,
        "longitude": 139.651388,
        "address": "东京都大田区蒲田5-XX-XX",
        "prefecture": "东京都",
        "city": "大田区",
    },
    "271122": {
        "storeId": "271122",
        "storeName": "布施駅前店",
        "latitude": 34.6643761,
        "longitude": 135.5593888,
        "address": "大阪府东大阪市XX町X-X-X",
        "prefecture": "大阪府",
        "city": "东大阪市",
    },
    "330090": {
        "storeId": "330090",
        "storeName": "新宿店",
        "latitude": 35.6896,
        "longitude": 139.7006,
        "address": "东京都新宿区新宿3-XX-XX",
        "prefecture": "东京都",
        "city": "新宿区",
    },
    "271100": {
        "storeId": "271100",
        "storeName": "梅田店",
        "latitude": 34.7024,
        "longitude": 135.4959,
        "address": "大阪府大阪市北区梅田1-XX-XX",
        "prefecture": "大阪府",
        "city": "大阪市",
    },
    "330200": {
        "storeId": "330200",
        "storeName": "渋谷店",
        "latitude": 35.6598,
        "longitude": 139.7006,
        "address": "东京都渋谷区渋谷2-XX-XX",
        "prefecture": "东京都",
        "city": "渋谷区",
    },
    "271200": {
        "storeId": "271200",
        "storeName": "心斎橋店",
        "latitude": 34.6751,
        "longitude": 135.5022,
        "address": "大阪府大阪市中央区心斎橋筋1-XX-XX",
        "prefecture": "大阪府",
        "city": "大阪市",
    },
    "330300": {
        "storeId": "330300",
        "storeName": "池袋店",
        "latitude": 35.7295,
        "longitude": 139.7109,
        "address": "东京都豊島区南池袋1-XX-XX",
        "prefecture": "东京都",
        "city": "豊島区",
    },
    "271300": {
        "storeId": "271300",
        "storeName": "難波店",
        "latitude": 34.6661,
        "longitude": 135.5000,
        "address": "大阪府大阪市中央区難波3-XX-XX",
        "prefecture": "大阪府",
        "city": "大阪市",
    },
}


def load_shop_info() -> dict:
    """从人流数据CSV加载店铺信息。"""
    traffic_csv = DATA_ROOT / "raw" / "traffic" / "matched_with_meshdata_results.csv"

    if not traffic_csv.exists():
        return DEFAULT_SHOPS

    try:
        df = pd.read_csv(traffic_csv)
        df = df.drop_duplicates(subset=["store_CD"])

        shops = {}
        for _, row in df.iterrows():
            store_id = str(int(row["store_CD"]))
            shops[store_id] = {
                "storeId": store_id,
                "storeName": row["store_name"],
                "latitude": float(row["lat"]),
                "longitude": float(row["lon"]),
                "address": None,
                "prefecture": None,
                "city": None,
            }
        return shops
    except Exception as exc:
        log_error(f"加载店铺信息失败: {exc}")
        # 失败时仍返回可用示例，保证接口稳定
        return {
            "330155": DEFAULT_SHOPS["330155"],
            "271122": DEFAULT_SHOPS["271122"],
        }


def _build_available_input_codes(
    *,
    has_satellite: bool,
    has_traffic: bool,
    has_promotion: bool,
) -> list[str]:
    codes = ["11", "12"]
    if has_satellite:
        codes.append("22")
    if has_satellite and has_traffic and has_promotion:
        codes.append("32")
    if has_satellite and has_traffic:
        codes.append("42")
    if has_satellite and has_promotion:
        codes.append("52")
    return codes


def _get_store_capabilities(store_id: str) -> dict:
    fallback = {
        "hasSatellite": False,
        "hasTraffic": False,
        "hasPromotion": False,
        "availableInputCodes": ["11", "12"],
    }
    if MonthlyFeatureStore is None:
        return fallback

    try:
        availability = MonthlyFeatureStore.get_shop_availability(store_id)
    except Exception as exc:
        log_error(f"读取店铺能力失败 {store_id}: {exc}")
        return fallback

    has_satellite = bool(availability.has_satellite)
    has_traffic = bool(availability.has_traffic)
    has_promotion = bool(availability.has_promotion)
    return {
        "hasSatellite": has_satellite,
        "hasTraffic": has_traffic,
        "hasPromotion": has_promotion,
        "availableInputCodes": _build_available_input_codes(
            has_satellite=has_satellite,
            has_traffic=has_traffic,
            has_promotion=has_promotion,
        ),
    }


def _build_store(store_data: dict) -> Store:
    merged = dict(store_data)
    merged.update(_get_store_capabilities(str(store_data.get("storeId") or "")))
    return Store(**merged)


def get_all_stores() -> List[Store]:
    """获取所有店铺列表。"""
    shop_info = load_shop_info()
    return [_build_store(store) for store in shop_info.values()]


def get_store_by_id(store_id: str) -> Optional[Store]:
    """根据店铺ID获取店铺信息。"""
    shop_info = load_shop_info()
    store_data = shop_info.get(store_id)
    if store_data:
        return _build_store(store_data)
    return None


def search_stores(keyword: str) -> List[Store]:
    """搜索店铺。"""
    shop_info = load_shop_info()
    results = []
    keyword_lower = keyword.lower()

    for store_data in shop_info.values():
        store_id = str(store_data.get("storeId") or "")
        store_name = str(store_data.get("storeName") or "")
        address = str(store_data.get("address") or "")
        city = str(store_data.get("city") or "")

        if (
            keyword_lower in store_id.lower()
            or keyword_lower in store_name.lower()
            or keyword_lower in address.lower()
            or keyword_lower in city.lower()
        ):
            results.append(_build_store(store_data))

    return results
