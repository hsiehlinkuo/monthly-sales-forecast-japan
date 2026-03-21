# -*- coding: utf-8 -*-
"""
任务1月度标准化特征总表。

目标：
1. 用一张 store x month 粒度的 parquet 覆盖销量 / 人流 / 促销 / 趋势 / Prompt 选择所需信息。
2. 运行时只读这张总表，不再依赖分散的小 JSON / 小 parquet。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import pandas as pd

try:
    from utils.task1_prompt_registry import select_prompt_type_by_capabilities
except ModuleNotFoundError:
    from task1_monthly_prediction.utils.task1_prompt_registry import select_prompt_type_by_capabilities


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_ROOT / "raw"
RAW_SALES_DIR = RAW_DATA_DIR / "sales"
TRAFFIC_CSV = RAW_DATA_DIR / "traffic" / "matched_with_meshdata_results.csv"
PROMOTION_CSV = RAW_DATA_DIR / "promotion" / "HokaTwitter_filtered_marked_with_shop.csv"
SATELLITE_DIR = RAW_DATA_DIR / "satellite"
SHOP_STATS_EXCEL = RAW_DATA_DIR / "shop_sales_stats.xlsx"
PROCESSED_DATA_DIR = DATA_ROOT / "processed"
MONTHLY_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "task1_monthly_features.parquet"

SHOPS_WITH_PROMOTION = {
    "330155": "山陽下市店",
    "282007": "西宮北インター店",
    "272085": "諸口店",
    "274145": "星田店",
    "310112": "立川店",
    "430079": "神水店",
}

LEVEL_RANGES = [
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


def _month_sort_key(month: str) -> tuple[int, int]:
    return int(month[:4]), int(month[4:])


def _month_columns(stats_df: pd.DataFrame) -> list[str]:
    months = [str(col) for col in stats_df.columns if str(col).isdigit() and len(str(col)) == 6]
    return sorted(months, key=_month_sort_key)


def _next_month(month: str, all_months: list[str]) -> Optional[str]:
    try:
        idx = all_months.index(month)
    except ValueError:
        return None
    if idx + 1 >= len(all_months):
        return None
    return all_months[idx + 1]


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _normalize_shop_id(value: Any) -> Optional[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return str(int(float(text)))
    except (TypeError, ValueError):
        return text


def _parse_payload_json(value: Any) -> Optional[Dict[str, Any]]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        if not value:
            return None
        return json.loads(value)
    return None


def _parse_list_json(value: Any) -> list[Any]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        if not value:
            return []
        return json.loads(value)
    return []


def _load_stats_df() -> pd.DataFrame:
    return pd.read_excel(SHOP_STATS_EXCEL, engine="openpyxl")


def _load_shop_master() -> pd.DataFrame:
    stats_df = _load_stats_df()[["店舗コード", "店舗名"]].copy()
    stats_df["shop_id"] = stats_df["店舗コード"].map(_normalize_shop_id)
    stats_df["shop_name"] = stats_df["店舗名"].astype(str).str.strip()
    stats_df = stats_df[["shop_id", "shop_name"]].dropna().drop_duplicates("shop_id")

    traffic_df = pd.read_csv(TRAFFIC_CSV, usecols=["store_CD", "store_name"]).copy()
    traffic_df["shop_id"] = traffic_df["store_CD"].map(_normalize_shop_id)
    traffic_df["shop_name"] = traffic_df["store_name"].astype(str).str.strip()
    traffic_df = traffic_df[["shop_id", "shop_name"]].dropna().drop_duplicates("shop_id")

    merged = pd.concat([stats_df, traffic_df], ignore_index=True)
    merged = merged.dropna(subset=["shop_id", "shop_name"]).drop_duplicates("shop_id", keep="first")
    return merged.sort_values("shop_id").reset_index(drop=True)


def _build_sales_month_summary() -> Dict[str, Dict[str, Dict[str, Any]]]:
    monthly: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for path in sorted(RAW_SALES_DIR.glob("*.xlsx"), key=lambda item: item.name):
        month = path.name[:6]
        if not month.isdigit():
            continue
        df = pd.read_excel(
            path,
            engine="openpyxl",
            usecols=["店舗名", "売上高", "メニューCD", "メニュー名"],
            dtype={"メニューCD": str},
        )
        df["店舗名"] = df["店舗名"].astype(str).str.strip()
        df["売上高"] = pd.to_numeric(df["売上高"], errors="coerce").fillna(0)
        df["メニューCD"] = df["メニューCD"].fillna("").astype(str).str.strip()
        df["メニュー名"] = df["メニュー名"].fillna("").astype(str).str.strip()

        shop_map: Dict[str, Dict[str, Any]] = {}
        for shop_name, group in df.groupby("店舗名", sort=False):
            pairs_df = group[["メニューCD", "メニュー名"]]
            pairs_df = pairs_df[(pairs_df["メニューCD"] != "") & (pairs_df["メニュー名"] != "")]
            pairs_df = pairs_df.drop_duplicates()
            pair_records = [
                {"menu_cd": row["メニューCD"], "menu_name": row["メニュー名"]}
                for _, row in pairs_df.iterrows()
            ]
            shop_map[shop_name] = {
                "sales_amount_xlsx": float(group["売上高"].sum()),
                "menu_current": [record["menu_name"] for record in pair_records],
                "menu_pairs": pair_records,
            }
        monthly[month] = shop_map
    return monthly


def _build_traffic_month_summary() -> Dict[tuple[str, str], int]:
    df = pd.read_csv(TRAFFIC_CSV).copy()
    df["shop_id"] = df["store_CD"].map(_normalize_shop_id)
    df["month"] = pd.to_datetime(df["year_month"], errors="coerce").dt.strftime("%Y%m")
    for col in ("ex_volume_home_plus", "ex_volume_office_plus", "ex_volume_other_plus"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    df["traffic_total"] = df["ex_volume_home_plus"] + df["ex_volume_office_plus"] + df["ex_volume_other_plus"]
    grouped = (
        df.dropna(subset=["shop_id", "month"])
        .groupby(["shop_id", "month"], dropna=False)["traffic_total"]
        .sum()
    )
    return {(shop_id, month): int(value) for (shop_id, month), value in grouped.to_dict().items()}


def _split_shop_targets(raw_value: Any) -> list[str]:
    text = str(raw_value or "").strip()
    if not text:
        return []
    if text.lower() == "all":
        return ["all"]
    parts = re.split(r"[;,/、，\s]+", text)
    return [part.strip() for part in parts if part.strip()]


def _build_promotion_month_summary() -> tuple[Dict[str, list[dict]], Dict[tuple[str, str], list[dict]]]:
    if not PROMOTION_CSV.exists():
        return {}, {}

    df = pd.read_csv(PROMOTION_CSV).copy()
    if df.empty:
        return {}, {}
    df["createdAt"] = pd.to_datetime(df["createdAt"], errors="coerce")
    df = df.dropna(subset=["createdAt"]).copy()
    df["month"] = df["createdAt"].dt.strftime("%Y%m")

    all_posts: Dict[str, list[dict]] = {}
    targeted_posts: Dict[tuple[str, str], list[dict]] = {}

    for _, row in df.iterrows():
        record = {
            "release time of sales promotion": row["createdAt"].isoformat(),
            "details of sales promotion": str(row.get("text", "")),
        }
        month = str(row["month"])
        targets = _split_shop_targets(row.get("Shop"))
        if not targets:
            continue
        if "all" in [target.lower() for target in targets]:
            all_posts.setdefault(month, []).append(record)
            continue
        for target in targets:
            targeted_posts.setdefault((target, month), []).append(record)
    return all_posts, targeted_posts


def _combine_promotions(
    *,
    shop_name: str,
    month: str,
    all_posts_by_month: Dict[str, list[dict]],
    targeted_posts_by_shop_month: Dict[tuple[str, str], list[dict]],
) -> list[dict]:
    combined: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for record in all_posts_by_month.get(month, []):
        key = (
            str(record.get("release time of sales promotion", "")),
            str(record.get("details of sales promotion", "")),
        )
        if key not in seen:
            seen.add(key)
            combined.append(record)
    for record in targeted_posts_by_shop_month.get((shop_name, month), []):
        key = (
            str(record.get("release time of sales promotion", "")),
            str(record.get("details of sales promotion", "")),
        )
        if key not in seen:
            seen.add(key)
            combined.append(record)
    return combined


def _compute_trend(stats_row: pd.Series, month: str, all_months: list[str]) -> str:
    mon = int(month[4:])
    changes: list[str] = []
    for year in (2022, 2023, 2024, 2025):
        curr = f"{year}{mon:02d}"
        nxt = f"{year + 1}01" if mon == 12 else f"{year}{mon + 1:02d}"
        if curr not in all_months or nxt not in all_months:
            continue
        curr_val = pd.to_numeric(stats_row.get(curr), errors="coerce")
        next_val = pd.to_numeric(stats_row.get(nxt), errors="coerce")
        if pd.isna(curr_val) or pd.isna(next_val) or curr_val <= 0 or next_val <= 0:
            continue
        if next_val > curr_val:
            changes.append("up")
        elif next_val < curr_val:
            changes.append("down")
        else:
            changes.append("same")
    if not changes:
        return "fluctuating"
    if changes.count("up") == len(changes):
        return "upward"
    if changes.count("down") == len(changes):
        return "downward"
    return "fluctuating"


@dataclass(frozen=True)
class ShopAvailability:
    shop_id: str
    shop_name: str
    has_satellite: bool
    has_traffic: bool
    has_promotion: bool
    available_months: list[str]


def build_monthly_feature_dataframe() -> pd.DataFrame:
    shop_master = _load_shop_master()
    stats_df = _load_stats_df().copy()
    stats_df["shop_id"] = stats_df["店舗コード"].map(_normalize_shop_id)
    stats_df["shop_name"] = stats_df["店舗名"].astype(str).str.strip()
    stats_df = stats_df.drop_duplicates("shop_id")
    month_cols = _month_columns(stats_df)
    stats_lookup = stats_df.set_index("shop_id", drop=False)

    sales_summary = _build_sales_month_summary()
    traffic_summary = _build_traffic_month_summary()
    all_posts_by_month, targeted_posts_by_shop_month = _build_promotion_month_summary()

    rows: list[Dict[str, Any]] = []
    for _, shop in shop_master.iterrows():
        shop_id = str(shop["shop_id"])
        shop_name = str(shop["shop_name"])
        stats_row = stats_lookup.loc[shop_id] if shop_id in stats_lookup.index else None
        has_satellite = (SATELLITE_DIR / f"{shop_id}.png").exists()

        for month in month_cols:
            next_month = _next_month(month, month_cols)
            sales_info = sales_summary.get(month, {}).get(shop_name, {})
            next_sales_info = sales_summary.get(next_month, {}).get(shop_name, {}) if next_month else {}

            stats_current = None
            stats_next = None
            if stats_row is not None:
                current_raw = pd.to_numeric(stats_row.get(month), errors="coerce")
                next_raw = pd.to_numeric(stats_row.get(next_month), errors="coerce") if next_month else pd.NA
                stats_current = float(current_raw) if pd.notna(current_raw) else None
                stats_next = float(next_raw) if pd.notna(next_raw) else None

            sales_amount_xlsx = float(sales_info.get("sales_amount_xlsx", 0.0))
            effective_sales_amount = sales_amount_xlsx or float(stats_current or 0.0)
            sales_level_current = sales_to_level(effective_sales_amount) if effective_sales_amount > 0 else None

            menu_current = list(sales_info.get("menu_current", []))
            current_pairs = {
                (item["menu_cd"], item["menu_name"])
                for item in sales_info.get("menu_pairs", [])
            }
            next_pairs = {
                (item["menu_cd"], item["menu_name"])
                for item in next_sales_info.get("menu_pairs", [])
            }
            removed = sorted(f"-{name}" for _, name in (current_pairs - next_pairs))
            added = sorted(f"+{name}" for _, name in (next_pairs - current_pairs))
            menu_change_next = removed + added if next_month else []

            traffic_current = traffic_summary.get((shop_id, month))
            traffic_next = traffic_summary.get((shop_id, next_month)) if next_month else None
            has_traffic_prompt = traffic_current is not None and traffic_next is not None

            promotion_current = _combine_promotions(
                shop_name=shop_name,
                month=month,
                all_posts_by_month=all_posts_by_month,
                targeted_posts_by_shop_month=targeted_posts_by_shop_month,
            )
            promotion_next = (
                _combine_promotions(
                    shop_name=shop_name,
                    month=next_month,
                    all_posts_by_month=all_posts_by_month,
                    targeted_posts_by_shop_month=targeted_posts_by_shop_month,
                )
                if next_month
                else []
            )
            promotion_raw_available = bool(promotion_current or promotion_next)
            promotion_effective = shop_id in SHOPS_WITH_PROMOTION and promotion_raw_available

            prompt_type = select_prompt_type_by_capabilities(
                has_satellite=has_satellite,
                has_traffic=has_traffic_prompt,
                has_promotion=promotion_effective,
                no_satellite_prompt="输入11",
            )

            sales_payload: Dict[str, Any] = {
                "current month": month,
                "sales level in current month": sales_level_current,
                "menu in current month": menu_current,
                "menu change in the next month": menu_change_next,
            }
            if has_traffic_prompt:
                sales_payload["surrounding crowd flow volume in current month"] = int(traffic_current)
                sales_payload["surrounding crowd flow volume in the next month"] = int(traffic_next)

            promotion_payload = {
                "sales promotion in current month": promotion_current,
                "sales promotion in the next month": promotion_next,
            }

            trend_label = _compute_trend(stats_row, month, month_cols) if stats_row is not None else "fluctuating"
            actual_next_level = sales_to_level(stats_next) if stats_next and stats_next > 0 else None

            rows.append(
                {
                    "shop_id": shop_id,
                    "shop_name": shop_name,
                    "month": month,
                    "next_month": next_month,
                    "sales_amount_xlsx_current": sales_amount_xlsx,
                    "sales_amount_stats_current": stats_current,
                    "sales_level_current": sales_level_current,
                    "menu_current_json": _json_dumps(menu_current),
                    "menu_change_next_json": _json_dumps(menu_change_next),
                    "traffic_current": traffic_current,
                    "traffic_next": traffic_next,
                    "promotion_current_json": _json_dumps(promotion_current),
                    "promotion_next_json": _json_dumps(promotion_next),
                    "trend_label": trend_label,
                    "actual_sales_amount_next": stats_next,
                    "actual_sales_level_next": actual_next_level,
                    "has_satellite": has_satellite,
                    "satellite_image_path": str(SATELLITE_DIR / f"{shop_id}.png") if has_satellite else None,
                    "has_traffic": has_traffic_prompt,
                    "has_promotion_raw": promotion_raw_available,
                    "has_promotion": promotion_effective,
                    "prompt_type": prompt_type,
                    "sales_payload_json": _json_dumps(sales_payload),
                    "promotion_payload_json": _json_dumps(promotion_payload),
                }
            )

    df = pd.DataFrame(rows)
    return df.sort_values(["shop_id", "month"]).reset_index(drop=True)


def write_monthly_feature_table(output_path: Path = MONTHLY_FEATURE_TABLE_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = build_monthly_feature_dataframe()
    df.to_parquet(output_path, index=False)
    return output_path


class MonthlyFeatureStore:
    _df_cache: Optional[pd.DataFrame] = None

    @classmethod
    def load_df(cls, *, force_reload: bool = False) -> pd.DataFrame:
        if cls._df_cache is None or force_reload:
            if not MONTHLY_FEATURE_TABLE_PATH.exists():
                raise FileNotFoundError(f"标准化月度总表不存在: {MONTHLY_FEATURE_TABLE_PATH}")
            cls._df_cache = pd.read_parquet(MONTHLY_FEATURE_TABLE_PATH)
            cls._df_cache["shop_id"] = cls._df_cache["shop_id"].map(str)
            cls._df_cache["month"] = cls._df_cache["month"].map(str)
        return cls._df_cache

    @classmethod
    def resolve_shop(cls, *, shop_name: Optional[str] = None, shop_id: Optional[str] = None) -> tuple[str, str]:
        df = cls.load_df()
        if shop_id:
            sid = str(shop_id)
            rows = df[df["shop_id"] == sid]
            if rows.empty:
                raise ValueError(f"找不到店铺ID: {shop_id}")
            return sid, str(rows.iloc[0]["shop_name"])
        if shop_name:
            rows = df[df["shop_name"] == str(shop_name)]
            if rows.empty:
                raise ValueError(f"找不到店铺: {shop_name}")
            row = rows.iloc[0]
            return str(row["shop_id"]), str(row["shop_name"])
        raise ValueError("必须提供 shop_name 或 shop_id")

    @classmethod
    def get_shop_rows(cls, shop_id: str) -> pd.DataFrame:
        df = cls.load_df()
        rows = df[df["shop_id"] == str(shop_id)].copy()
        return rows.sort_values("month").reset_index(drop=True)

    @classmethod
    def get_row(cls, shop_id: str, month: str) -> Optional[Dict[str, Any]]:
        rows = cls.get_shop_rows(shop_id)
        row = rows[rows["month"] == str(month)]
        if row.empty:
            return None
        return row.iloc[0].to_dict()

    @classmethod
    def get_shop_availability(cls, shop_id: str) -> ShopAvailability:
        rows = cls.get_shop_rows(shop_id)
        if rows.empty:
            raise ValueError(f"标准化月度总表中不存在店铺: {shop_id}")
        first = rows.iloc[0]
        available_months = sorted(rows["month"].astype(str).tolist(), key=_month_sort_key)
        return ShopAvailability(
            shop_id=str(first["shop_id"]),
            shop_name=str(first["shop_name"]),
            has_satellite=bool(first.get("has_satellite", False)),
            has_traffic=bool(rows["has_traffic"].fillna(False).any()),
            has_promotion=bool(rows["has_promotion"].fillna(False).any()),
            available_months=available_months,
        )

    @classmethod
    def get_sales_payload(cls, shop_id: str, month: str) -> Optional[Dict[str, Any]]:
        row = cls.get_row(shop_id, month)
        if not row:
            return None
        return _parse_payload_json(row.get("sales_payload_json"))

    @classmethod
    def get_promotion_payload(cls, shop_id: str, month: str) -> Optional[Dict[str, Any]]:
        row = cls.get_row(shop_id, month)
        if not row:
            return None
        return _parse_payload_json(row.get("promotion_payload_json"))

    @classmethod
    def get_trend(cls, shop_id: str, month: str) -> str:
        row = cls.get_row(shop_id, month)
        if not row:
            return "fluctuating"
        return str(row.get("trend_label") or "fluctuating")

    @classmethod
    def get_prompt_type(cls, shop_id: str, month: str) -> str:
        row = cls.get_row(shop_id, month)
        if not row:
            raise ValueError(f"找不到店铺 {shop_id} 月份 {month} 的Prompt类型")
        return str(row["prompt_type"])

    @classmethod
    def get_ground_truth_levels(cls, shop_id: str) -> Dict[str, int]:
        rows = cls.get_shop_rows(shop_id)
        truth: Dict[str, int] = {}
        for _, row in rows.iterrows():
            month = str(row["month"])
            level = row.get("sales_level_current")
            if pd.notna(level):
                truth[month] = int(level)
        return truth

    @classmethod
    def get_real_sales_amount(cls, shop_id: str, month: str) -> Optional[float]:
        row = cls.get_row(shop_id, month)
        if not row:
            return None
        value = row.get("sales_amount_stats_current")
        if value is None or pd.isna(value):
            return None
        return float(value)

    @classmethod
    def get_available_months(cls, shop_id: str) -> list[str]:
        return cls.get_shop_availability(shop_id).available_months
