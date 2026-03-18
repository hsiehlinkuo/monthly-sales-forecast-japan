#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成销量JSON文件（含人流数据）

用法：
    python generate_sales_with_traffic_json.py --shop "山陽下市店"
    python generate_sales_with_traffic_json.py --shop-id 330155
"""
import re
import glob
import json
import argparse
from pathlib import Path
from typing import List, Tuple
import pandas as pd
from parquet_utils import write_payload_parquet

# 路径配置
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_ROOT = SCRIPT_DIR.parent
RAW_SALES_DIR = DATA_ROOT / "raw" / "sales"
TRAFFIC_CSV = DATA_ROOT / "raw" / "traffic" / "matched_with_meshdata_results.csv"
OUTPUT_ROOT = DATA_ROOT / "processed"

# 销售等级区间
LEVEL_RANGES: List[Tuple[float, float, int]] = [
    (0, 10_000, 1),
    (10_000, 100_000, 2),
    (100_000, 300_000, 3),
    (300_000, 900_000, 4),
    (900_000, 1_500_000, 5),
    (1_500_000, 2_100_000, 6),
    (2_100_000, 2_700_000, 7),
    (2_700_000, 3_000_000, 8),
    (3_000_000, 3_300_000, 9),
    (3_300_000, 3_600_000, 10),
    (3_600_000, 3_900_000, 11),
    (3_900_000, 4_500_000, 12),
    (4_500_000, 5_100_000, 13),
    (5_100_000, 5_700_000, 14),
    (5_700_000, 6_300_000, 15),
    (6_300_000, 6_900_000, 16),
    (6_900_000, 7_500_000, 17),
    (7_500_000, 8_100_000, 18),
    (8_100_000, 10_000_000, 19),
]


def sales_to_level(sales: float) -> int:
    for low, high, lvl in LEVEL_RANGES:
        if low <= sales < high:
            return lvl
    return 20


def extract_month_from_filename(name: str) -> str:
    m = re.match(r"^(\d{6})_", name)
    if not m:
        raise ValueError(f"文件名不符合约定：{name}")
    return m.group(1)


def yyyymm_to_dash(yyyymm: str) -> str:
    return f"{yyyymm[:4]}-{yyyymm[4:]}"


def get_shop_id(shop_name: str) -> str:
    df = pd.read_csv(TRAFFIC_CSV)
    row = df[df["store_name"] == shop_name]
    if row.empty:
        raise ValueError(f"找不到店铺: {shop_name}")
    return str(int(row["store_CD"].iloc[0]))


def get_shop_name(shop_id: str) -> str:
    df = pd.read_csv(TRAFFIC_CSV)
    row = df[df["store_CD"] == int(shop_id)]
    if row.empty:
        raise ValueError(f"找不到店铺ID: {shop_id}")
    return row["store_name"].iloc[0]


def build_traffic_map(shop_name: str) -> dict:
    """构建人流数据映射"""
    df = pd.read_csv(TRAFFIC_CSV)
    df = df[df["store_name"] == shop_name]
    df = df[df["weekday_holiday_flag"].isin(["h", "w"])]
    
    df["sum3"] = (
        df["ex_volume_home_plus"].fillna(0) +
        df["ex_volume_office_plus"].fillna(0) +
        df["ex_volume_other_plus"].fillna(0)
    )
    
    g = df.groupby("year_month")["sum3"].sum()
    return {k: int(v) for k, v in g.to_dict().items()}


def process_shop(shop_name: str, shop_id: str):
    """处理单个店铺"""
    output_dir = OUTPUT_ROOT / f"shop_{shop_id}" / "sales"
    output_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = output_dir / f"{shop_id}_sales.parquet"
    
    # 构建人流映射
    traffic_map = build_traffic_map(shop_name)
    
    # 获取所有Excel文件
    pattern = str(RAW_SALES_DIR / "*.xlsx")
    paths = sorted(glob.glob(pattern))
    
    if not paths:
        print(f"未找到销量数据文件")
        return
    
    paths = sorted([Path(p) for p in paths], key=lambda p: extract_month_from_filename(p.name))
    
    # 逐月处理
    monthly = []
    for path in paths:
        yyyymm = extract_month_from_filename(path.name)
        df = pd.read_excel(path, engine="openpyxl", dtype={"メニューCD": str})
        
        df["店舗名"] = df["店舗名"].astype(str).str.strip()
        shop_df = df[df["店舗名"] == shop_name]
        
        if shop_df.empty:
            sales = 0.0
            menu_list = []
            pairs = set()
        else:
            sales = float(pd.to_numeric(shop_df["売上高"], errors="coerce").fillna(0).sum())
            
            seen = set()
            pairs = set()
            menu_list = []
            for _, row in shop_df.iterrows():
                cd = str(row.get("メニューCD", "")).strip()
                name = str(row.get("メニュー名", "")).strip()
                if cd and (cd, name) not in seen:
                    seen.add((cd, name))
                    pairs.add((cd, name))
                    menu_list.append(name)
        
        # 获取人流数据
        traffic = traffic_map.get(yyyymm_to_dash(yyyymm), 0)
        
        monthly.append({
            "month": yyyymm,
            "sales": sales,
            "level": sales_to_level(sales),
            "menu": menu_list,
            "pairs": pairs,
            "traffic": traffic,
        })
    
    # 计算菜单变化
    for i in range(len(monthly) - 1):
        this_pairs = monthly[i]["pairs"]
        next_pairs = monthly[i + 1]["pairs"]
        removed = sorted([f"-{name}" for (cd, name) in (this_pairs - next_pairs)])
        added = sorted([f"+{name}" for (cd, name) in (next_pairs - this_pairs)])
        monthly[i]["menu_change"] = removed + added
    
    if monthly:
        monthly[-1]["menu_change"] = []
    
    # 写出JSON（最后一月不写）
    parquet_rows = []
    for i in range(len(monthly) - 1):
        m = monthly[i]
        next_m = monthly[i + 1]
        
        payload = {
            "current month": m["month"],
            "sales level in current month": m["level"],
            "menu in current month": m["menu"],
            "menu change in the next month": m["menu_change"],
            "surrounding crowd flow volume in current month": m["traffic"],
            "surrounding crowd flow volume in the next month": next_m["traffic"],
        }
        out_path = output_dir / f"{shop_id}_{m['month']}.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        parquet_rows.append({"month": m["month"], "payload": payload})

    parquet_ok = write_payload_parquet(parquet_rows, parquet_path, kind="sales")
    if parquet_ok:
        print(f"店铺 {shop_name} ({shop_id}): 已写入Parquet {parquet_path.name}")
    
    print(f"店铺 {shop_name} ({shop_id}): 生成 {len(monthly)-1} 个JSON文件（含人流）")


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--shop", type=str, help="店铺名称")
    group.add_argument("--shop-id", type=str, help="店铺ID")
    args = parser.parse_args()
    
    if args.shop:
        shop_name = args.shop
        shop_id = get_shop_id(shop_name)
    else:
        shop_id = args.shop_id
        shop_name = get_shop_name(shop_id)
    
    process_shop(shop_name, shop_id)


if __name__ == "__main__":
    main()
