# -*- coding: utf-8 -*-
"""
data_check 销量统计表相关纯逻辑组件。
"""
from __future__ import annotations

from typing import Iterable, List, Optional

import pandas as pd


def normalize_shop_code_series(series: pd.Series) -> pd.Series:
    """
    统一店铺编码表现形式，去除尾部 .0。
    """
    return series.astype(str).str.replace(".0", "", regex=False)


def find_shop_row_in_stats(df: pd.DataFrame, shop_name: Optional[str], shop_id: Optional[str]) -> pd.DataFrame:
    """
    在统计表中查找店铺行（优先名称，再用店铺ID兜底）。
    """
    shop_row = pd.DataFrame()
    if shop_name:
        shop_row = df[df["店舗名"] == shop_name]
    if shop_row.empty and shop_id:
        codes = normalize_shop_code_series(df["店舗コード"])
        shop_row = df[codes == str(shop_id)]
    return shop_row


def is_month_column(column_name: object) -> bool:
    col = str(column_name)
    return col.isdigit() and len(col) == 6


def extract_positive_months_from_row(row: pd.Series, columns: Iterable[object]) -> List[str]:
    """
    提取值>0的月份列。
    """
    available_months: List[str] = []
    for col in columns:
        if not is_month_column(col):
            continue
        val = row.get(col)
        if pd.notna(val) and val > 0:
            available_months.append(str(col))
    return sorted(available_months)
