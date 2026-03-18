# -*- coding: utf-8 -*-
"""
data_check 的文件名解析纯逻辑组件。
"""
from __future__ import annotations

from typing import Callable, Iterable, List, Optional


def extract_sales_month_from_stem(stem: str) -> Optional[str]:
    """
    解析销量JSON文件名中的月份:
    330155_202204 -> 202204
    """
    parts = stem.split("_")
    if len(parts) < 2:
        return None
    month = parts[1]
    if len(month) == 6 and month.isdigit():
        return month
    return None


def extract_promotion_month_from_stem(stem: str) -> Optional[str]:
    """
    解析促销JSON文件名中的月份:
    330155_202204_promotion -> 202204
    """
    parts = stem.split("_")
    if len(parts) < 3:
        return None
    month = parts[1]
    if len(month) == 6 and month.isdigit():
        return month
    return None


def collect_months_from_stems(
    stems: Iterable[str],
    *,
    extractor: Callable[[str], Optional[str]],
) -> List[str]:
    """
    从文件stem集合中提取月份并排序。
    """
    months: List[str] = []
    for stem in stems:
        month = extractor(stem)
        if month:
            months.append(month)
    return sorted(months)
