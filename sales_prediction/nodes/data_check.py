# -*- coding: utf-8 -*-
"""
数据检查与生成节点

职责：
1. 检查店铺是否存在于原始数据中
2. 检查各类数据（销量、人流、促销、卫星图）的可用性
3. 对比原始数据与已生成的JSON文件
4. 如果缺失则自动调用生成脚本
5. 返回数据可用性报告
"""
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

sys.path.append(str(Path(__file__).parent.parent))

from state import GraphState
from config import (
    PROJECT_ROOT, DATA_ROOT, RAW_SALES_DIR, TRAFFIC_CSV,
    PROMOTION_CSV, SATELLITE_DIR, PROCESSED_DATA_DIR,
    TRAIN_MONTHS, PREDICT_MONTHS, SHOPS_WITH_PROMOTION
)


class DataChecker:
    """数据检查器"""
    
    def __init__(self, shop_name: str = None, shop_id: str = None):
        """
        初始化数据检查器
        
        Args:
            shop_name: 店铺名称
            shop_id: 店铺ID（二选一）
        """
        self.shop_name = shop_name
        self.shop_id = shop_id
        self._resolve_shop_info()
    
    def _resolve_shop_info(self):
        """解析店铺信息（名称和ID互相转换）"""
        if not TRAFFIC_CSV.exists():
            raise FileNotFoundError(f"人流数据CSV不存在: {TRAFFIC_CSV}")
        
        df = pd.read_csv(TRAFFIC_CSV)
        
        if self.shop_name and not self.shop_id:
            row = df[df["store_name"] == self.shop_name]
            if row.empty:
                raise ValueError(f"找不到店铺: {self.shop_name}")
            self.shop_id = str(int(row["store_CD"].iloc[0]))
        
        elif self.shop_id and not self.shop_name:
            row = df[df["store_CD"] == int(self.shop_id)]
            if row.empty:
                raise ValueError(f"找不到店铺ID: {self.shop_id}")
            self.shop_name = row["store_name"].iloc[0]
        
        elif not self.shop_name and not self.shop_id:
            raise ValueError("必须提供 shop_name 或 shop_id")
    
    def check_raw_data(self) -> Dict[str, any]:
        """
        检查原始数据可用性
        
        Returns:
            {
                "sales": {"available": bool, "months": List[str]},
                "traffic": {"available": bool, "months": List[str]},
                "promotion": {"available": bool, "months": List[str]},
                "satellite": {"available": bool, "path": str}
            }
        """
        result = {
            "sales": self._check_raw_sales(),
            "traffic": self._check_raw_traffic(),
            "promotion": self._check_raw_promotion(),
            "satellite": self._check_satellite(),
        }
        return result
    
    def _check_raw_sales(self) -> Dict:
        """检查原始销量数据 - 使用shop_sales_stats.xlsx快速检查"""
        # 优先使用shop_sales_stats.xlsx快速检查（包含所有店铺所有月份的汇总数据）
        stats_file = DATA_ROOT / "raw" / "shop_sales_stats.xlsx"
        if stats_file.exists():
            try:
                df = pd.read_excel(stats_file, engine="openpyxl")
                # 查找店铺（通过店铺名或店铺ID）
                shop_row = None
                if self.shop_name:
                    shop_row = df[df["店舗名"] == self.shop_name]
                if (shop_row is None or shop_row.empty) and self.shop_id:
                    df["店舗コード"] = df["店舗コード"].astype(str).str.replace(".0", "", regex=False)
                    shop_row = df[df["店舗コード"] == str(self.shop_id)]
                
                if shop_row is None or shop_row.empty:
                    return {"available": False, "months": [], "reason": "店铺不在统计表中"}
                
                # 获取有数据的月份（值>0的列）
                available_months = []
                for col in df.columns:
                    if str(col).isdigit() and len(str(col)) == 6:  # 月份列如 202204
                        val = shop_row[col].iloc[0]
                        if pd.notna(val) and val > 0:
                            available_months.append(str(col))
                
                return {
                    "available": len(available_months) > 0,
                    "months": sorted(available_months),
                    "count": len(available_months)
                }
            except Exception as e:
                print(f"[data_check] 读取统计表失败: {e}，回退到逐文件检查")
        
        # 回退方案：逐个检查Excel文件（较慢）
        if not RAW_SALES_DIR.exists():
            return {"available": False, "months": [], "reason": "销量目录不存在"}
        
        available_months = []
        for xlsx in sorted(RAW_SALES_DIR.glob("*.xlsx")):
            name = xlsx.stem
            if name[:6].isdigit():
                month = name[:6]
                try:
                    df = pd.read_excel(xlsx, engine="openpyxl")
                    df["店舗名"] = df["店舗名"].astype(str).str.strip()
                    if self.shop_name in df["店舗名"].values:
                        available_months.append(month)
                except Exception:
                    pass
        
        return {
            "available": len(available_months) > 0,
            "months": available_months,
            "count": len(available_months)
        }
    
    def _check_raw_traffic(self) -> Dict:
        """检查原始人流数据"""
        if not TRAFFIC_CSV.exists():
            return {"available": False, "months": [], "reason": "人流CSV不存在"}
        
        try:
            df = pd.read_csv(TRAFFIC_CSV)
            shop_df = df[df["store_name"] == self.shop_name]
            
            if shop_df.empty:
                return {"available": False, "months": [], "reason": "店铺无人流数据"}
            
            # 获取有数据的月份
            months = shop_df["year_month"].dropna().unique().tolist()
            # 转换格式 2022-04 -> 202204
            months = [m.replace("-", "") for m in months if isinstance(m, str)]
            months = sorted(set(months))
            
            return {
                "available": len(months) > 0,
                "months": months,
                "count": len(months)
            }
        except Exception as e:
            return {"available": False, "months": [], "reason": str(e)}
    
    def _check_raw_promotion(self) -> Dict:
        """检查原始促销数据"""
        # 首先检查该店铺是否在有促销数据的店铺列表中
        if self.shop_id not in SHOPS_WITH_PROMOTION:
            return {"available": False, "months": [], "reason": f"该店铺不在促销数据店铺列表中"}
        
        if not PROMOTION_CSV.exists():
            return {"available": False, "months": [], "reason": "促销CSV不存在"}
        
        try:
            df = pd.read_csv(PROMOTION_CSV)
            # 促销数据是全店通用的，检查是否有数据
            if df.empty:
                return {"available": False, "months": [], "reason": "促销数据为空"}
            
            # 获取有数据的月份
            if "month" in df.columns:
                months = df["month"].dropna().unique().tolist()
                months = [str(m) for m in months]
            else:
                months = []
            
            return {
                "available": True,
                "months": sorted(months),
                "count": len(months)
            }
        except Exception as e:
            return {"available": False, "months": [], "reason": str(e)}
    
    def _check_satellite(self) -> Dict:
        """检查卫星图像"""
        if not SATELLITE_DIR.exists():
            return {"available": False, "path": None, "reason": "卫星图目录不存在"}
        
        path = SATELLITE_DIR / f"{self.shop_id}.png"
        if path.exists():
            return {"available": True, "path": str(path)}
        else:
            return {"available": False, "path": None, "reason": f"未找到 {self.shop_id}.png"}
    
    def check_processed_data(self) -> Dict[str, any]:
        """
        检查已生成的JSON数据
        
        Returns:
            {
                "sales_json": {"available": bool, "months": List[str], "count": int},
                "promotion_json": {"available": bool, "months": List[str], "count": int}
            }
        """
        shop_dir = PROCESSED_DATA_DIR / f"shop_{self.shop_id}"
        sales_dir = shop_dir / "sales"
        promo_dir = shop_dir / "promotion"
        
        # 检查销量JSON
        sales_months = []
        if sales_dir.exists():
            for f in sales_dir.glob(f"{self.shop_id}_*.json"):
                # 330155_202204.json -> 202204
                parts = f.stem.split("_")
                if len(parts) >= 2:
                    sales_months.append(parts[1])
        
        # 检查促销JSON
        promo_months = []
        if promo_dir.exists():
            for f in promo_dir.glob(f"{self.shop_id}_*_promotion.json"):
                # 330155_202204_promotion.json -> 202204
                parts = f.stem.split("_")
                if len(parts) >= 2:
                    promo_months.append(parts[1])
        
        return {
            "sales_json": {
                "available": len(sales_months) > 0,
                "months": sorted(sales_months),
                "count": len(sales_months)
            },
            "promotion_json": {
                "available": len(promo_months) > 0,
                "months": sorted(promo_months),
                "count": len(promo_months)
            }
        }
    
    def compare_and_report(self) -> Dict:
        """
        对比原始数据和已生成数据，生成报告
        
        Returns:
            {
                "raw": {...},
                "processed": {...},
                "missing": {
                    "sales_json": List[str],  # 缺失的月份
                    "promotion_json": List[str]
                },
                "needs_generation": bool,
                "recommendation": str
            }
        """
        raw = self.check_raw_data()
        processed = self.check_processed_data()
        
        # 计算缺失的月份
        all_months = TRAIN_MONTHS + PREDICT_MONTHS
        
        # 销量JSON缺失检查
        raw_sales_months = set(raw["sales"]["months"])
        processed_sales_months = set(processed["sales_json"]["months"])
        needed_months = set(all_months) & raw_sales_months  # 需要的且原始数据有的
        missing_sales = sorted(needed_months - processed_sales_months)
        
        # 促销JSON缺失检查（如果原始数据有促销）
        missing_promo = []
        if raw["promotion"]["available"]:
            processed_promo_months = set(processed["promotion_json"]["months"])
            missing_promo = sorted(needed_months - processed_promo_months)
        
        needs_generation = len(missing_sales) > 0
        
        # 生成建议
        if not raw["sales"]["available"]:
            recommendation = "错误: 原始销量数据中没有该店铺的数据"
        elif needs_generation:
            recommendation = f"需要生成 {len(missing_sales)} 个月份的销量JSON"
        else:
            recommendation = "数据完整，可以开始预测"
        
        return {
            "shop_id": self.shop_id,
            "shop_name": self.shop_name,
            "raw": raw,
            "processed": processed,
            "missing": {
                "sales_json": missing_sales,
                "promotion_json": missing_promo
            },
            "needs_generation": needs_generation,
            "recommendation": recommendation
        }


def generate_sales_json(shop_name: str, shop_id: str, with_traffic: bool = True) -> bool:
    """
    调用数据生成脚本
    
    Args:
        shop_name: 店铺名称
        shop_id: 店铺ID
        with_traffic: 是否包含人流数据
    
    Returns:
        是否成功
    """
    scripts_dir = DATA_ROOT / "scripts"
    
    if with_traffic:
        script = scripts_dir / "generate_sales_with_traffic_json.py"
    else:
        script = scripts_dir / "generate_sales_json.py"
    
    if not script.exists():
        print(f"[generate] 脚本不存在: {script}")
        return False
    
    try:
        print(f"[generate] 运行脚本: {script.name}")
        result = subprocess.run(
            [sys.executable, str(script), "--shop", shop_name],
            capture_output=True,
            text=True,
            cwd=str(scripts_dir)
        )
        
        if result.returncode == 0:
            print(f"[generate] 成功: {result.stdout}")
            return True
        else:
            print(f"[generate] 失败: {result.stderr}")
            return False
    except Exception as e:
        print(f"[generate] 异常: {e}")
        return False


def check_and_prepare_data(state: GraphState) -> dict:
    """
    数据检查与准备节点
    
    职责：
    1. 检查原始数据可用性
    2. 检查已生成的JSON文件
    3. 对比并生成缺失的数据
    4. 返回数据可用性报告
    """
    print(f"\n{'='*50}")
    print(f"[data_check] 开始检查数据")
    print(f"{'='*50}")
    
    shop_name = state.get("shop_name")
    shop_id = state.get("shop_id")
    
    try:
        # 1. 初始化检查器
        checker = DataChecker(shop_name=shop_name, shop_id=shop_id)
        shop_id = checker.shop_id
        shop_name = checker.shop_name
        
        print(f"[data_check] 店铺: {shop_name} ({shop_id})")
        
        # 2. 生成对比报告
        report = checker.compare_and_report()
        
        # 3. 打印报告
        print(f"\n[data_check] === 原始数据检查 ===")
        print(f"  销量数据: {'✓' if report['raw']['sales']['available'] else '✗'} ({report['raw']['sales'].get('count', 0)}个月)")
        print(f"  人流数据: {'✓' if report['raw']['traffic']['available'] else '✗'} ({report['raw']['traffic'].get('count', 0)}个月)")
        print(f"  促销数据: {'✓' if report['raw']['promotion']['available'] else '✗'}")
        print(f"  卫星图像: {'✓' if report['raw']['satellite']['available'] else '✗'}")
        
        print(f"\n[data_check] === 已生成数据检查 ===")
        print(f"  销量JSON: {report['processed']['sales_json']['count']}个文件")
        print(f"  促销JSON: {report['processed']['promotion_json']['count']}个文件")
        
        # 4. 检查是否需要生成数据
        if not report['raw']['sales']['available']:
            print(f"\n[data_check] 错误: 原始销量数据中没有该店铺")
            return {
                "shop_id": shop_id,
                "shop_name": shop_name,
                "error": f"原始销量数据中没有店铺 {shop_name} 的数据"
            }
        
        if report['needs_generation']:
            missing_count = len(report['missing']['sales_json'])
            print(f"\n[data_check] 需要生成 {missing_count} 个月份的JSON数据")
            print(f"[data_check] 缺失月份: {report['missing']['sales_json'][:5]}...")
            
            # 5. 自动生成数据
            print(f"\n[data_check] 开始自动生成数据...")
            has_traffic = report['raw']['traffic']['available']
            success = generate_sales_json(shop_name, shop_id, with_traffic=has_traffic)
            
            if success:
                print(f"[data_check] 数据生成完成")
                # 重新检查
                report = checker.compare_and_report()
            else:
                print(f"[data_check] 数据生成失败")
                return {
                    "shop_id": shop_id,
                    "shop_name": shop_name,
                    "error": "数据生成失败"
                }
        else:
            print(f"\n[data_check] 数据完整，无需生成")
        
        # 6. 返回结果
        print(f"\n[data_check] {report['recommendation']}")
        
        return {
            "shop_id": shop_id,
            "shop_name": shop_name,
            "data_report": report
        }
        
    except Exception as e:
        print(f"[data_check] 错误: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}
