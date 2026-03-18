#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成促销JSON文件

用法：
    python generate_promotion_json.py --shop "山陽下市店"
    python generate_promotion_json.py --shop-id 330155
"""
import json
import argparse
import re
from pathlib import Path
import pandas as pd
from parquet_utils import write_payload_parquet

# 路径配置
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_ROOT = SCRIPT_DIR.parent
PROMOTION_CSV = DATA_ROOT / "raw" / "promotion" / "HokaTwitter_filtered_marked_with_shop.csv"
TRAFFIC_CSV = DATA_ROOT / "raw" / "traffic" / "matched_with_meshdata_results.csv"
OUTPUT_ROOT = DATA_ROOT / "processed"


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


def month_floor(ts: pd.Timestamp) -> pd.Timestamp:
    return pd.Timestamp(year=ts.year, month=ts.month, day=1)


def filter_shop(df: pd.DataFrame, shop_name: str) -> pd.DataFrame:
    s = df["Shop"].astype(str)
    shop_name_escaped = re.escape(shop_name)
    exact = s.str.fullmatch(shop_name_escaped, case=False, na=False)
    # 兼容“多个店名拼接在同一字段”的场景，要求命中边界，避免子串误匹配
    delimited = s.str.contains(
        rf"(^|[;,/、，\s]){shop_name_escaped}($|[;,/、，\s])",
        case=False,
        regex=True,
        na=False,
    )
    mask = (s.str.lower() == "all") | exact | delimited
    return df.loc[mask].copy()


def process_shop(shop_name: str, shop_id: str):
    """处理单个店铺"""
    output_dir = OUTPUT_ROOT / f"shop_{shop_id}" / "promotion"
    output_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = output_dir / f"{shop_id}_promotion.parquet"
    
    # 读取促销数据
    if not PROMOTION_CSV.exists():
        print(f"促销数据文件不存在: {PROMOTION_CSV}")
        return
    
    df = pd.read_csv(PROMOTION_CSV)
    df["createdAt"] = pd.to_datetime(df["createdAt"], errors="coerce")
    df = df.dropna(subset=["createdAt"])
    
    # 过滤店铺
    fdf = filter_shop(df, shop_name)
    
    if fdf.empty:
        print(f"店铺 {shop_name} 无促销数据")
        return
    
    # 获取月份范围
    first_month = month_floor(fdf["createdAt"].min())
    last_month = month_floor(fdf["createdAt"].max())
    
    count = 0
    parquet_rows = []
    cur = first_month
    while cur < last_month:
        cur_end = cur + pd.offsets.MonthBegin(1)
        next_start = cur_end
        next_end = next_start + pd.offsets.MonthBegin(1)
        
        cur_df = fdf[(fdf["createdAt"] >= cur) & (fdf["createdAt"] < cur_end)]
        next_df = fdf[(fdf["createdAt"] >= next_start) & (fdf["createdAt"] < next_end)]
        
        def as_list(dfi):
            return [
                {
                    "release time of sales promotion": pd.to_datetime(r["createdAt"]).isoformat(),
                    "details of sales promotion": r["text"]
                }
                for _, r in dfi.iterrows()
            ]
        
        payload = {
            "sales promotion in current month": as_list(cur_df),
            "sales promotion in the next month": as_list(next_df),
        }
        
        fname = f"{shop_id}_{cur.strftime('%Y%m')}_promotion.json"
        with open(output_dir / fname, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        parquet_rows.append({"month": cur.strftime("%Y%m"), "payload": payload})
        
        count += 1
        cur = cur + pd.offsets.MonthBegin(1)

    parquet_ok = write_payload_parquet(parquet_rows, parquet_path, kind="promotion")
    if parquet_ok:
        print(f"店铺 {shop_name} ({shop_id}): 已写入Parquet {parquet_path.name}")
    
    print(f"店铺 {shop_name} ({shop_id}): 生成 {count} 个促销JSON文件")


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
