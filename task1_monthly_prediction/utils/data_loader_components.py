# -*- coding: utf-8 -*-
"""
DataLoader 纯逻辑组件（无文件IO）。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

try:
    from utils.task1_prompt_registry import select_prompt_type_by_capabilities
except ModuleNotFoundError:
    from task1_monthly_prediction.utils.task1_prompt_registry import select_prompt_type_by_capabilities


def choose_prompt_type(
    *,
    has_satellite: bool,
    has_traffic: bool,
    has_promotion: bool,
    no_satellite_prompt: str = "输入12",
) -> str:
    """
    按可用性选择Prompt类型。
    """
    return select_prompt_type_by_capabilities(
        has_satellite=has_satellite,
        has_traffic=has_traffic,
        has_promotion=has_promotion,
        no_satellite_prompt=no_satellite_prompt,
    )


def has_traffic_in_sales_json(sales_json: Optional[Dict[str, Any]], has_traffic_flag: bool) -> bool:
    """
    判断该月销量JSON是否包含人流字段。
    """
    if not sales_json or not has_traffic_flag:
        return False
    return "surrounding crowd flow volume in current month" in sales_json


def has_promotion_in_month(
    *,
    shop_id: str,
    promotion_json: Optional[Dict[str, Any]],
    shops_with_promotion: Iterable[str],
) -> bool:
    """
    判断该月促销数据是否可用（店铺白名单 + 当月字段内容）。
    """
    if shop_id not in set(shops_with_promotion) or not promotion_json:
        return False
    current = promotion_json.get("sales promotion in current month", [])
    next_month = promotion_json.get("sales promotion in the next month", [])
    return bool(current or next_month)
