# -*- coding: utf-8 -*-
"""
data_check 节点的纯逻辑组件（不含IO）。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Set, Tuple


def compute_needed_months(
    *,
    train_months: Sequence[str],
    predict_months: Sequence[str],
    raw_sales_months: Iterable[str],
) -> Set[str]:
    """
    计算“需要且原始数据可用”的月份集合。
    """
    all_months = set(train_months) | set(predict_months)
    return all_months & set(raw_sales_months)


def compute_missing_months(
    *,
    needed_months: Iterable[str],
    processed_sales_months: Iterable[str],
    promotion_available: bool,
    processed_promotion_months: Iterable[str],
) -> Tuple[List[str], List[str]]:
    """
    计算销量JSON与促销JSON缺失月份。
    """
    needed = set(needed_months)
    missing_sales = sorted(needed - set(processed_sales_months))

    missing_promo: List[str] = []
    if promotion_available:
        missing_promo = sorted(needed - set(processed_promotion_months))
    return missing_sales, missing_promo


def build_recommendation(*, raw_sales_available: bool, missing_sales_count: int) -> str:
    """
    根据可用性与缺失数量生成建议文本。
    """
    if not raw_sales_available:
        return "错误: 原始销量数据中没有该店铺的数据"
    if missing_sales_count > 0:
        return f"需要生成 {missing_sales_count} 个月份的销量JSON"
    return "数据完整，可以开始预测"


def extract_traffic_months(values: Iterable[object]) -> List[str]:
    """
    将 year_month 序列规范化为 YYYYMM 列表并去重排序。
    """
    months = []
    for value in values:
        if not isinstance(value, str):
            continue
        month = value.replace("-", "")
        if len(month) == 6 and month.isdigit():
            months.append(month)
    return sorted(set(months))


def extract_promotion_months(values: Iterable[object]) -> List[str]:
    """
    规范化促销month列，过滤空值并去重排序。
    """
    months = []
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if not text or text.lower() == "nan":
            continue
        months.append(text)
    return sorted(set(months))


def build_processed_entry(*, months: List[str], parquet_exists: bool) -> Dict[str, Any]:
    """
    组装 processed data 子项结构。
    """
    return {
        "available": len(months) > 0 or parquet_exists,
        "months": months,
        "count": len(months),
        "parquet": parquet_exists,
    }


def build_compare_report(
    *,
    shop_id: str,
    shop_name: str,
    raw: Dict[str, Any],
    processed: Dict[str, Any],
    missing_sales: List[str],
    missing_promo: List[str],
) -> Dict[str, Any]:
    """
    组装 compare_and_report 返回结构。
    """
    needs_generation = len(missing_sales) > 0
    recommendation = build_recommendation(
        raw_sales_available=raw["sales"]["available"],
        missing_sales_count=len(missing_sales),
    )
    return {
        "shop_id": shop_id,
        "shop_name": shop_name,
        "raw": raw,
        "processed": processed,
        "missing": {
            "sales_json": missing_sales,
            "promotion_json": missing_promo,
        },
        "needs_generation": needs_generation,
        "recommendation": recommendation,
    }
