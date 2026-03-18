# -*- coding: utf-8 -*-
"""
数据加载工具
"""
import json
import base64
from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd

try:
    from config import (
        TRAFFIC_CSV, SATELLITE_DIR, PROCESSED_DATA_DIR,
        SHOP_STATS_EXCEL, SHOPS_WITH_PROMOTION
    )
    from utils.data_loader_components import (
        choose_prompt_type,
        has_promotion_in_month,
        has_traffic_in_sales_json,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.config import (
        TRAFFIC_CSV, SATELLITE_DIR, PROCESSED_DATA_DIR,
        SHOP_STATS_EXCEL, SHOPS_WITH_PROMOTION
    )
    from task1_monthly_prediction.utils.data_loader_components import (
        choose_prompt_type,
        has_promotion_in_month,
        has_traffic_in_sales_json,
    )


class DataLoader:
    """数据加载器"""
    _traffic_df_cache: Optional[pd.DataFrame] = None
    _shop_stats_df_cache: Optional[pd.DataFrame] = None
    
    def __init__(self, shop_name: str):
        self.shop_name = shop_name
        self.shop_id = self._get_shop_id()
        self.output_dir = PROCESSED_DATA_DIR / f"shop_{self.shop_id}"
        self.sales_dir = self.output_dir / "sales"
        self.promotion_dir = self.output_dir / "promotion"
        self.sales_parquet_path = self.sales_dir / f"{self.shop_id}_sales.parquet"
        self.promotion_parquet_path = self.promotion_dir / f"{self.shop_id}_promotion.parquet"
        self._sales_payload_map: Optional[Dict[str, Dict]] = None
        self._promotion_payload_map: Optional[Dict[str, Dict]] = None
    
    def _get_shop_id(self) -> str:
        """从人流CSV获取店铺ID"""
        df = self._load_traffic_df()
        row = df[df["store_name"] == self.shop_name]
        
        if row.empty:
            raise ValueError(f"找不到店铺: {self.shop_name}")
        
        return str(int(row["store_CD"].iloc[0]))

    @classmethod
    def _load_traffic_df(cls) -> pd.DataFrame:
        """加载并缓存人流CSV。"""
        if cls._traffic_df_cache is not None:
            return cls._traffic_df_cache
        if not TRAFFIC_CSV.exists():
            raise FileNotFoundError(f"人流数据CSV不存在: {TRAFFIC_CSV}")
        cls._traffic_df_cache = pd.read_csv(TRAFFIC_CSV)
        return cls._traffic_df_cache

    @classmethod
    def _load_shop_stats_df(cls) -> Optional[pd.DataFrame]:
        """加载并缓存销量统计Excel。"""
        if not SHOP_STATS_EXCEL.exists():
            return None
        if cls._shop_stats_df_cache is not None:
            return cls._shop_stats_df_cache
        cls._shop_stats_df_cache = pd.read_excel(SHOP_STATS_EXCEL)
        return cls._shop_stats_df_cache
    
    def check_availability(self) -> Dict[str, bool]:
        """检测各类数据可用性"""
        return {
            "satellite": self._has_satellite(),
            "traffic": self._has_traffic(),
            "promotion": self._has_promotion(),
        }
    
    def _has_satellite(self) -> bool:
        return (SATELLITE_DIR / f"{self.shop_id}.png").exists()
    
    def _has_traffic(self) -> bool:
        try:
            df = self._load_traffic_df()
        except Exception:
            return False
        return self.shop_name in df["store_name"].values
    
    def _has_promotion(self) -> bool:
        """检查店铺是否有促销数据"""
        # 首先检查该店铺是否在有促销数据的店铺列表中
        if self.shop_id not in SHOPS_WITH_PROMOTION:
            return False
        
        # 然后检查是否有促销Parquet或JSON文件
        if self.promotion_parquet_path.exists():
            return True
        if self.promotion_dir.exists():
            return len(list(self.promotion_dir.glob("*.json"))) > 0
        return False

    def _load_payload_map_from_parquet(self, parquet_path: Path) -> Optional[Dict[str, Dict]]:
        """从Parquet加载 month -> payload 映射。"""
        if not parquet_path.exists():
            return None

        try:
            df = pd.read_parquet(parquet_path, columns=["month", "payload_json"])
            payload_map: Dict[str, Dict] = {}
            for _, row in df.iterrows():
                month = str(row.get("month", ""))
                payload_json = row.get("payload_json")
                if not month or payload_json is None:
                    continue
                if isinstance(payload_json, str):
                    payload_map[month] = json.loads(payload_json)
                elif isinstance(payload_json, dict):
                    payload_map[month] = payload_json
            return payload_map
        except Exception as e:
            print(f"[DataLoader] Parquet读取失败 {parquet_path.name}: {e}")
            return None

    def _get_sales_payload_map(self) -> Dict[str, Dict]:
        if self._sales_payload_map is not None:
            return self._sales_payload_map
        self._sales_payload_map = self._load_payload_map_from_parquet(self.sales_parquet_path) or {}
        return self._sales_payload_map

    def _get_promotion_payload_map(self) -> Dict[str, Dict]:
        if self._promotion_payload_map is not None:
            return self._promotion_payload_map
        self._promotion_payload_map = self._load_payload_map_from_parquet(self.promotion_parquet_path) or {}
        return self._promotion_payload_map
    
    def select_prompt_type(self, availability: Dict[str, bool]) -> str:
        """根据数据可用性选择Prompt类型（店铺级别）"""
        has_prm = availability["promotion"] and self.shop_id in SHOPS_WITH_PROMOTION
        return choose_prompt_type(
            has_satellite=availability["satellite"],
            has_traffic=availability["traffic"],
            has_promotion=has_prm,
            no_satellite_prompt="输入12",
        )
    
    def select_prompt_type_for_month(self, month: str, has_satellite: bool, has_traffic: bool) -> str:
        """
        根据该月份实际可用的数据选择Prompt类型
        
        Args:
            month: 月份 YYYYMM
            has_satellite: 店铺是否有卫星图像
            has_traffic: 店铺是否有人流数据
        
        Returns:
            Prompt类型
        """
        sales_json = self.load_sales_json(month)
        has_trf_this_month = has_traffic_in_sales_json(sales_json, has_traffic)

        promotion_json = self.load_promotion_json(month)
        has_prm_this_month = has_promotion_in_month(
            shop_id=self.shop_id,
            promotion_json=promotion_json,
            shops_with_promotion=SHOPS_WITH_PROMOTION,
        )

        return choose_prompt_type(
            has_satellite=has_satellite,
            has_traffic=has_trf_this_month,
            has_promotion=has_prm_this_month,
            no_satellite_prompt="输入11",
        )
    
    def load_sales_json(self, month: str) -> Optional[Dict]:
        """加载指定月份的销量数据（Parquet优先，JSON兜底）"""
        payload_map = self._get_sales_payload_map()
        if month in payload_map:
            return payload_map[month]

        path = self.sales_dir / f"{self.shop_id}_{month}.json"
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def load_promotion_json(self, month: str) -> Optional[Dict]:
        """加载指定月份的促销数据（Parquet优先，JSON兜底）"""
        payload_map = self._get_promotion_payload_map()
        if month in payload_map:
            return payload_map[month]

        path = self.promotion_dir / f"{self.shop_id}_{month}_promotion.json"
        if not path.exists():
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def load_satellite_base64(self) -> Optional[str]:
        """加载卫星图像为base64"""
        path = SATELLITE_DIR / f"{self.shop_id}.png"
        if not path.exists():
            return None
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    
    def load_ground_truth(self) -> Dict[str, int]:
        """从生成的JSON文件和shop_sales_stats.xlsx中提取真实销售等级"""
        truth = {}
        
        # 首先从Parquet或JSON中读取
        payload_map = self._get_sales_payload_map()
        if payload_map:
            for data in payload_map.values():
                month = data.get("current month")
                level = data.get("sales level in current month")
                if month and level:
                    truth[month] = level
        elif self.sales_dir.exists():
            for f in sorted(self.sales_dir.glob(f"{self.shop_id}_*.json")):
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                    month = data.get("current month")
                    level = data.get("sales level in current month")
                    if month and level:
                        truth[month] = level
        
        # 然后从shop_sales_stats.xlsx补充缺失的月份（如202503）
        stats_df = self._load_shop_stats_df()
        if stats_df is not None:
            try:
                df = stats_df
                shop_row = df[df["店舗コード"] == int(self.shop_id)]
                if shop_row.empty:
                    shop_row = df[df["店舗名"] == self.shop_name]
                
                if not shop_row.empty:
                    shop_row = shop_row.iloc[0]
                    # 检查所有月份列
                    for col in df.columns:
                        if str(col).isdigit() and len(str(col)) == 6:
                            month = str(col)
                            if month not in truth:  # 只补充缺失的
                                sales = shop_row.get(col, 0)
                                if pd.notna(sales) and sales > 0:
                                    level = self._sales_to_level(sales)
                                    truth[month] = level
            except Exception as e:
                print(f"[load_ground_truth] 读取统计表失败: {e}")
        
        return truth
    
    def _sales_to_level(self, sales: float) -> int:
        """将销售额转换为等级"""
        try:
            from config import LEVEL_RANGES
        except ModuleNotFoundError:
            from task1_monthly_prediction.config import LEVEL_RANGES
        for low, high, lvl in LEVEL_RANGES:
            if low <= sales < high:
                return lvl
        return 20
    
    def get_trend(self, month: str) -> str:
        """
        获取指定月份的趋势（当月→下月的历史变化规律）
        使用该店铺3年整的数据统计
        """
        stats_df = self._load_shop_stats_df()
        if stats_df is None:
            return "fluctuating"
        
        try:
            df = stats_df
            
            # 找到该店铺的行
            shop_row = df[df["店舗コード"] == int(self.shop_id)]
            if shop_row.empty:
                shop_row = df[df["店舗名"] == self.shop_name]
            
            if shop_row.empty:
                return "fluctuating"

            shop_row = shop_row.iloc[0]
            mon = int(month[4:])

            # 收集历史变化
            changes = []
            
            for year in [2022, 2023, 2024, 2025]:
                curr_col = f"{year}{mon:02d}"
                if mon == 12:
                    next_col = f"{year+1}01"
                else:
                    next_col = f"{year}{mon+1:02d}"
                
                if curr_col not in df.columns or next_col not in df.columns:
                    continue
                
                curr_val = shop_row.get(curr_col, 0)
                next_val = shop_row.get(next_col, 0)
                
                if pd.isna(curr_val) or pd.isna(next_val) or curr_val == 0 or next_val == 0:
                    continue
                
                if next_val > curr_val:
                    changes.append("up")
                elif next_val < curr_val:
                    changes.append("down")
                else:
                    changes.append("same")
            
            if not changes:
                return "fluctuating"
            
            up_count = changes.count("up")
            down_count = changes.count("down")
            
            if up_count == len(changes):
                return "upward"
            elif down_count == len(changes):
                return "downward"
            else:
                return "fluctuating"
                
        except Exception as e:
            print(f"[get_trend] 错误: {e}")
            return "fluctuating"
    
    def get_real_sales_amount(self, month: str) -> Optional[float]:
        """从shop_sales_stats.xlsx获取指定月份的真实销售额"""
        stats_df = self._load_shop_stats_df()
        if stats_df is None:
            return None
        
        try:
            df = stats_df
            
            # 找到该店铺的行
            shop_row = df[df["店舗コード"] == int(self.shop_id)]
            if shop_row.empty:
                shop_row = df[df["店舗名"] == self.shop_name]
            
            if shop_row.empty:
                return None
            
            shop_row = shop_row.iloc[0]
            
            # 检查该月份列是否存在
            if month in df.columns:
                sales = shop_row.get(month, 0)
                if pd.notna(sales) and sales > 0:
                    return float(sales)
            
            return None
            
        except Exception as e:
            print(f"[get_real_sales_amount] 错误: {e}")
            return None
    
    def get_available_months(self) -> List[str]:
        """获取已有数据的月份列表（Parquet优先）"""
        payload_map = self._get_sales_payload_map()
        if payload_map:
            return sorted(payload_map.keys())
        if not self.sales_dir.exists():
            return []
        
        months = []
        for f in self.sales_dir.glob(f"{self.shop_id}_*.json"):
            # 从文件名提取月份
            name = f.stem  # 330155_202204
            parts = name.split("_")
            if len(parts) >= 2:
                months.append(parts[1])
        
        return sorted(months)
