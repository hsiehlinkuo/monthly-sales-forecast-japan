# -*- coding: utf-8 -*-
"""
数据检查与自动生成工具

职责：
1. 检查店铺的各类数据是否存在
2. 对比原始数据与已处理数据，发现遗漏
3. 自动调用生成脚本补全缺失数据
4. 返回实际可用的数据类型
"""
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import pandas as pd

sys.path.append(str(Path(__file__).parent.parent))
from config import (
    PROJECT_ROOT, DATA_ROOT, RAW_SALES_DIR, TRAFFIC_CSV,
    SATELLITE_DIR, PROCESSED_DATA_DIR, PROMOTION_CSV,
    TRAIN_MONTHS, PREDICT_MONTHS
)


class DataChecker:
    """数据检查器"""
    
    def __init__(self, shop_id: str = None, shop_name: str = None):
        """
        初始化数据检查器
        
        Args:
            shop_id: 店铺ID
            shop_name: 店铺名称
        """
        if not shop_id and not shop_name:
            raise ValueError("必须提供 shop_id 或 shop_name")
        
        self.shop_id = shop_id
        self.shop_name = shop_name
        
        # 如果只有一个，获取另一个
        if not self.shop_id:
            self.shop_id = self._get_shop_id_from_name(shop_name)
        if not self.shop_name:
            self.shop_name = self._get_shop_name_from_id(shop_id)
        
        self.processed_dir = PROCESSED_DATA_DIR / f"shop_{self.shop_id}"
        self.sales_dir = self.processed_dir / "sales"
        self.promotion_dir = self.processed_dir / "promotion"
        
        # 数据生成脚本路径
        self.scripts_dir = DATA_ROOT / "scripts"
    
    def _get_shop_id_from_name(self, shop_name: str) -> str:
        """从店铺名获取ID"""
        if TRAFFIC_CSV.exists():
            df = pd.read_csv(TRAFFIC_CSV)
            row = df[df["store_name"] == shop_name]
            if not row.empty:
                return str(int(row["store_CD"].iloc[0]))
        raise ValueError(f"找不到店铺: {shop_name}")
    
    def _get_shop_name_from_id(self, shop_id: str) -> str:
        """从店铺ID获取名称"""
        if TRAFFIC_CSV.exists():
            df = pd.read_csv(TRAFFIC_CSV)
            row = df[df["store_CD"] == int(shop_id)]
            if not row.empty:
                return row["store_name"].iloc[0]
        raise ValueError(f"找不到店铺ID: {shop_id}")
    
    def check_raw_data(self) -> Dict[str, any]:
        """
        检查原始数据可用性
        
        Returns:
            {
                "sales": {"exists": bool, "months": List[str]},
                "traffic": {"exists": bool, "has_shop": bool},
                "satellite": {"exists": bool},
                "promotion": {"exists": bool, "has_shop": bool}
            }
        """
        result = {}
        
        # 1. 检查销量原始数据
        sales_months = []
        if RAW_SALES_DIR.exists():
            for f in RAW_SALES_DIR.glob("*.xlsx"):
                # 提取月份 YYYYMM
                name = f.name
                if name[:6].isdigit():
                    sales_months.append(name[:6])
        result["sales"] = {
            "exists": len(sales_months) > 0,
            "months": sorted(sales_months)
        }
        
        # 2. 检查人流数据
        traffic_exists = TRAFFIC_CSV.exists()
        traffic_has_shop = False
        if traffic_exists:
            df = pd.read_csv(TRAFFIC_CSV)
            traffic_has_shop = self.shop_name in df["store_name"].values
        result["traffic"] = {
            "exists": traffic_exists,
            "has_shop": traffic_has_shop
        }
        
        # 3. 检查卫星图像
        satellite_path = SATELLITE_DIR / f"{self.shop_id}.png"
        result["satellite"] = {
            "exists": satellite_path.exists()
        }
        
        # 4. 检查促销数据
        promotion_exists = PROMOTION_CSV.exists()
        promotion_has_shop = False
        if promotion_exists:
            try:
                df = pd.read_csv(PROMOTION_CSV)
                # 检查是否有该店铺的数据（可能需要根据实际列名调整）
                if "store_id" in df.columns:
                    promotion_has_shop = int(self.shop_id) in df["store_id"].values
                elif "shop_id" in df.columns:
                    promotion_has_shop = int(self.shop_id) in df["shop_id"].values
                else:
                    # 假设有数据
                    promotion_has_shop = True
            except Exception:
                pass
        result["promotion"] = {
            "exists": promotion_exists,
            "has_shop": promotion_has_shop
        }
        
        return result
    
    def check_processed_data(self) -> Dict[str, any]:
        """
        检查已处理数据
        
        Returns:
            {
                "sales": {"exists": bool, "months": List[str], "has_traffic": bool},
                "promotion": {"exists": bool, "months": List[str]}
            }
        """
        result = {}
        
        # 1. 检查销量JSON
        sales_months = []
        has_traffic = False
        if self.sales_dir.exists():
            for f in self.sales_dir.glob(f"{self.shop_id}_*.json"):
                # 提取月份
                parts = f.stem.split("_")
                if len(parts) >= 2:
                    sales_months.append(parts[1])
                
                # 检查是否包含人流数据
                if not has_traffic:
                    import json
                    with open(f, "r", encoding="utf-8") as fp:
                        data = json.load(fp)
                        if "surrounding crowd flow volume in current month" in data:
                            has_traffic = True
        
        result["sales"] = {
            "exists": len(sales_months) > 0,
            "months": sorted(sales_months),
            "has_traffic": has_traffic
        }
        
        # 2. 检查促销JSON
        promotion_months = []
        if self.promotion_dir.exists():
            for f in self.promotion_dir.glob(f"{self.shop_id}_*_promotion.json"):
                parts = f.stem.split("_")
                if len(parts) >= 2:
                    promotion_months.append(parts[1])
        
        result["promotion"] = {
            "exists": len(promotion_months) > 0,
            "months": sorted(promotion_months)
        }
        
        return result
    
    def find_missing_months(self) -> Dict[str, List[str]]:
        """
        找出缺失的月份
        
        Returns:
            {
                "sales": List[str],  # 缺失的销量JSON月份
                "promotion": List[str]  # 缺失的促销JSON月份
            }
        """
        raw = self.check_raw_data()
        processed = self.check_processed_data()
        
        # 需要的月份（训练+预测，但最后一个月不需要JSON）
        all_months = TRAIN_MONTHS + PREDICT_MONTHS
        needed_months = all_months[:-1]  # 最后一个月不需要
        
        # 销量数据缺失
        available_raw_sales = set(raw["sales"]["months"])
        available_processed_sales = set(processed["sales"]["months"])
        
        # 只检查原始数据存在但处理数据不存在的月份
        missing_sales = []
        for m in needed_months:
            if m in available_raw_sales and m not in available_processed_sales:
                missing_sales.append(m)
        
        # 促销数据缺失（如果原始数据存在）
        missing_promotion = []
        if raw["promotion"]["exists"] and raw["promotion"]["has_shop"]:
            available_processed_promo = set(processed["promotion"]["months"])
            for m in needed_months:
                if m not in available_processed_promo:
                    missing_promotion.append(m)
        
        return {
            "sales": missing_sales,
            "promotion": missing_promotion
        }
    
    def generate_missing_data(self, force: bool = False) -> Dict[str, bool]:
        """
        生成缺失的数据
        
        Args:
            force: 是否强制重新生成所有数据
        
        Returns:
            {"sales": bool, "promotion": bool} 是否成功生成
        """
        result = {"sales": False, "promotion": False}
        
        raw = self.check_raw_data()
        processed = self.check_processed_data()
        missing = self.find_missing_months()
        
        # 生成销量JSON
        need_generate_sales = force or len(missing["sales"]) > 0 or not processed["sales"]["exists"]
        
        if need_generate_sales and raw["sales"]["exists"]:
            print(f"[DataChecker] 为店铺 {self.shop_name} ({self.shop_id}) 生成销量JSON...")
            
            # 选择脚本：如果有人流数据，使用带人流的脚本
            if raw["traffic"]["has_shop"]:
                script = self.scripts_dir / "generate_sales_with_traffic_json.py"
                print(f"[DataChecker] 使用带人流数据的脚本")
            else:
                script = self.scripts_dir / "generate_sales_json.py"
                print(f"[DataChecker] 使用基础销量脚本（无人流数据）")
            
            if script.exists():
                try:
                    cmd = [sys.executable, str(script), "--shop-id", self.shop_id]
                    subprocess.run(cmd, check=True, cwd=str(self.scripts_dir))
                    result["sales"] = True
                    print(f"[DataChecker] 销量JSON生成成功")
                except subprocess.CalledProcessError as e:
                    print(f"[DataChecker] 销量JSON生成失败: {e}")
            else:
                print(f"[DataChecker] 脚本不存在: {script}")
        
        # 生成促销JSON（如果有脚本的话）
        promotion_script = self.scripts_dir / "generate_promotion_json.py"
        need_generate_promo = force or len(missing["promotion"]) > 0
        
        if need_generate_promo and raw["promotion"]["has_shop"] and promotion_script.exists():
            print(f"[DataChecker] 为店铺 {self.shop_name} ({self.shop_id}) 生成促销JSON...")
            try:
                cmd = [sys.executable, str(promotion_script), "--shop-id", self.shop_id]
                subprocess.run(cmd, check=True, cwd=str(self.scripts_dir))
                result["promotion"] = True
                print(f"[DataChecker] 促销JSON生成成功")
            except subprocess.CalledProcessError as e:
                print(f"[DataChecker] 促销JSON生成失败: {e}")
        
        return result
    
    def ensure_data_ready(self) -> Dict[str, any]:
        """
        确保数据准备就绪，返回实际可用的数据类型
        
        Returns:
            {
                "shop_id": str,
                "shop_name": str,
                "has_satellite": bool,
                "has_traffic": bool,
                "has_promotion": bool,
                "available_months": List[str],
                "status": str  # "ready", "partial", "no_data"
            }
        """
        print(f"\n{'='*50}")
        print(f"[DataChecker] 检查店铺数据: {self.shop_name} ({self.shop_id})")
        print(f"{'='*50}")
        
        # 1. 检查原始数据
        raw = self.check_raw_data()
        print(f"\n原始数据检查:")
        print(f"  - 销量Excel: {'✓' if raw['sales']['exists'] else '✗'} ({len(raw['sales']['months'])} 个月)")
        print(f"  - 人流CSV: {'✓' if raw['traffic']['has_shop'] else '✗'}")
        print(f"  - 卫星图像: {'✓' if raw['satellite']['exists'] else '✗'}")
        print(f"  - 促销CSV: {'✓' if raw['promotion']['has_shop'] else '✗'}")
        
        # 2. 检查已处理数据
        processed = self.check_processed_data()
        print(f"\n已处理数据检查:")
        print(f"  - 销量JSON: {'✓' if processed['sales']['exists'] else '✗'} ({len(processed['sales']['months'])} 个月)")
        print(f"  - 含人流数据: {'✓' if processed['sales']['has_traffic'] else '✗'}")
        print(f"  - 促销JSON: {'✓' if processed['promotion']['exists'] else '✗'} ({len(processed['promotion']['months'])} 个月)")
        
        # 3. 检查缺失