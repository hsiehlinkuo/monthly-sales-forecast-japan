# -*- coding: utf-8 -*-
"""
数据加载工具（只读标准化月度总表）。
"""
import base64
from typing import Dict, List, Optional

import pandas as pd

try:
    from config import SATELLITE_DIR, SHOP_STATS_EXCEL, TRAFFIC_CSV
    from utils.data_loader_components import choose_prompt_type
    from utils.monthly_feature_store import MonthlyFeatureStore
except ModuleNotFoundError:
    from task1_monthly_prediction.config import SATELLITE_DIR, SHOP_STATS_EXCEL, TRAFFIC_CSV
    from task1_monthly_prediction.utils.data_loader_components import choose_prompt_type
    from task1_monthly_prediction.utils.monthly_feature_store import MonthlyFeatureStore


class DataLoader:
    """任务1运行时数据加载器。"""
    _traffic_df_cache: Optional[pd.DataFrame] = None
    _shop_stats_df_cache: Optional[pd.DataFrame] = None

    def __init__(self, shop_name: str = None, shop_id: str = None):
        self.shop_id, self.shop_name = MonthlyFeatureStore.resolve_shop(
            shop_name=shop_name,
            shop_id=shop_id,
        )

    @classmethod
    def _load_traffic_df(cls) -> pd.DataFrame:
        if cls._traffic_df_cache is not None:
            return cls._traffic_df_cache
        if not TRAFFIC_CSV.exists():
            raise FileNotFoundError(f"人流数据CSV不存在: {TRAFFIC_CSV}")
        cls._traffic_df_cache = pd.read_csv(TRAFFIC_CSV)
        return cls._traffic_df_cache

    @classmethod
    def _load_shop_stats_df(cls) -> Optional[pd.DataFrame]:
        if not SHOP_STATS_EXCEL.exists():
            return None
        if cls._shop_stats_df_cache is not None:
            return cls._shop_stats_df_cache
        cls._shop_stats_df_cache = pd.read_excel(SHOP_STATS_EXCEL, engine="openpyxl")
        return cls._shop_stats_df_cache

    def check_availability(self) -> Dict[str, bool]:
        availability = MonthlyFeatureStore.get_shop_availability(self.shop_id)
        return {
            "satellite": availability.has_satellite,
            "traffic": availability.has_traffic,
            "promotion": availability.has_promotion,
        }

    def select_prompt_type(self, availability: Dict[str, bool]) -> str:
        """根据店铺级数据可用性选择Prompt类型。"""
        return choose_prompt_type(
            has_satellite=availability["satellite"],
            has_traffic=availability["traffic"],
            has_promotion=availability["promotion"],
            no_satellite_prompt="输入11",
        )

    def select_prompt_type_for_month(self, month: str, has_satellite: bool, has_traffic: bool) -> str:
        """根据月度总表中预计算的能力组合返回Prompt类型。"""
        return MonthlyFeatureStore.get_prompt_type(self.shop_id, month)

    def load_sales_json(self, month: str) -> Optional[Dict]:
        return MonthlyFeatureStore.get_sales_payload(self.shop_id, month)

    def load_promotion_json(self, month: str) -> Optional[Dict]:
        return MonthlyFeatureStore.get_promotion_payload(self.shop_id, month)

    def load_satellite_base64(self) -> Optional[str]:
        path = SATELLITE_DIR / f"{self.shop_id}.png"
        if not path.exists():
            return None
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def load_ground_truth(self) -> Dict[str, int]:
        return MonthlyFeatureStore.get_ground_truth_levels(self.shop_id)

    def get_trend(self, month: str) -> str:
        return MonthlyFeatureStore.get_trend(self.shop_id, month)

    def get_real_sales_amount(self, month: str) -> Optional[float]:
        return MonthlyFeatureStore.get_real_sales_amount(self.shop_id, month)

    def get_available_months(self) -> List[str]:
        return MonthlyFeatureStore.get_available_months(self.shop_id)
