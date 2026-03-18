#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从现有processed JSON批量构建Parquet缓存。

用法：
    python build_parquet_cache.py
    python build_parquet_cache.py --shop-id 330155
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

from parquet_utils import write_payload_parquet


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_ROOT = SCRIPT_DIR.parent
PROCESSED_ROOT = DATA_ROOT / "processed"


def _build_rows_from_json_files(paths: List[Path], month_extractor) -> List[Dict]:
    rows: List[Dict] = []
    for p in sorted(paths):
        try:
            with open(p, "r", encoding="utf-8") as f:
                payload = json.load(f)
            month = month_extractor(p, payload)
            if month:
                rows.append({"month": str(month), "payload": payload})
        except Exception as e:
            print(f"[parquet-cache] 跳过损坏文件 {p.name}: {e}")
    return rows


def build_for_shop(shop_dir: Path) -> None:
    shop_name = shop_dir.name  # shop_330155
    if not shop_name.startswith("shop_"):
        return
    shop_id = shop_name.split("_", 1)[1]

    sales_dir = shop_dir / "sales"
    promo_dir = shop_dir / "promotion"

    if sales_dir.exists():
        sales_jsons = list(sales_dir.glob(f"{shop_id}_*.json"))
        sales_rows = _build_rows_from_json_files(
            sales_jsons,
            month_extractor=lambda p, payload: payload.get("current month") or p.stem.split("_")[1],
        )
        if sales_rows:
            ok = write_payload_parquet(sales_rows, sales_dir / f"{shop_id}_sales.parquet", kind="sales")
            if ok:
                print(f"[parquet-cache] {shop_id}: sales.parquet 已生成 ({len(sales_rows)} rows)")

    if promo_dir.exists():
        promo_jsons = list(promo_dir.glob(f"{shop_id}_*_promotion.json"))
        promo_rows = _build_rows_from_json_files(
            promo_jsons,
            month_extractor=lambda p, payload: p.stem.split("_")[1] if len(p.stem.split("_")) >= 3 else None,
        )
        if promo_rows:
            ok = write_payload_parquet(promo_rows, promo_dir / f"{shop_id}_promotion.parquet", kind="promotion")
            if ok:
                print(f"[parquet-cache] {shop_id}: promotion.parquet 已生成 ({len(promo_rows)} rows)")


def main():
    parser = argparse.ArgumentParser(description="从JSON构建Parquet缓存")
    parser.add_argument("--shop-id", type=str, default=None, help="仅处理指定店铺ID")
    args = parser.parse_args()

    if not PROCESSED_ROOT.exists():
        print(f"processed目录不存在: {PROCESSED_ROOT}")
        return

    if args.shop_id:
        target = PROCESSED_ROOT / f"shop_{args.shop_id}"
        if target.exists():
            build_for_shop(target)
        else:
            print(f"店铺目录不存在: {target}")
        return

    for shop_dir in sorted(PROCESSED_ROOT.glob("shop_*")):
        build_for_shop(shop_dir)


if __name__ == "__main__":
    main()

