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
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

try:
    from state import GraphState
    from config import (
        PROJECT_ROOT, DATA_ROOT, RAW_SALES_DIR, TRAFFIC_CSV,
        PROMOTION_CSV, SATELLITE_DIR, PROCESSED_DATA_DIR,
        TRAIN_MONTHS, PREDICT_MONTHS, SHOPS_WITH_PROMOTION
    )
    from nodes.data_check_components import (
        build_compare_report,
        build_processed_entry,
        compute_missing_months,
        compute_needed_months,
        extract_promotion_months,
        extract_traffic_months,
    )
    from nodes.data_check_file_components import (
        collect_months_from_stems,
        extract_promotion_month_from_stem,
        extract_sales_month_from_stem,
    )
    from nodes.data_check_sales_components import (
        extract_positive_months_from_row,
        find_shop_row_in_stats,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState
    from task1_monthly_prediction.config import (
        PROJECT_ROOT, DATA_ROOT, RAW_SALES_DIR, TRAFFIC_CSV,
        PROMOTION_CSV, SATELLITE_DIR, PROCESSED_DATA_DIR,
        TRAIN_MONTHS, PREDICT_MONTHS, SHOPS_WITH_PROMOTION
    )
    from task1_monthly_prediction.nodes.data_check_components import (
        build_compare_report,
        build_processed_entry,
        compute_missing_months,
        compute_needed_months,
        extract_promotion_months,
        extract_traffic_months,
    )
    from task1_monthly_prediction.nodes.data_check_file_components import (
        collect_months_from_stems,
        extract_promotion_month_from_stem,
        extract_sales_month_from_stem,
    )
    from task1_monthly_prediction.nodes.data_check_sales_components import (
        extract_positive_months_from_row,
        find_shop_row_in_stats,
    )


class DataChecker:
    """数据检查器"""
    _traffic_df_cache: Optional[pd.DataFrame] = None
    _shop_stats_df_cache: Optional[pd.DataFrame] = None
    
    def __init__(self, shop_name: str = None, shop_id: str = None):
        """
        初始化数据检查器
        
        Args:
            shop_name: 店铺名称
            shop_id: 店铺ID（二选一）
        """
        self.shop_name = shop_name
        self.shop_id = shop_id
        self._raw_data_cache: Optional[Dict[str, any]] = None
        self._resolve_shop_info()

    @classmethod
    def _load_traffic_df(cls) -> pd.DataFrame:
        """加载并缓存人流CSV，避免重复IO。"""
        if cls._traffic_df_cache is not None:
            return cls._traffic_df_cache

        if not TRAFFIC_CSV.exists():
            raise FileNotFoundError(f"人流数据CSV不存在: {TRAFFIC_CSV}")

        cls._traffic_df_cache = pd.read_csv(TRAFFIC_CSV)
        return cls._traffic_df_cache

    @classmethod
    def _load_shop_stats_df(cls) -> Optional[pd.DataFrame]:
        """加载并缓存店铺销量统计Excel。"""
        stats_file = DATA_ROOT / "raw" / "shop_sales_stats.xlsx"
        if not stats_file.exists():
            return None

        if cls._shop_stats_df_cache is not None:
            return cls._shop_stats_df_cache

        cls._shop_stats_df_cache = pd.read_excel(stats_file, engine="openpyxl")
        return cls._shop_stats_df_cache
    
    def _resolve_shop_info(self):
        """解析店铺信息（名称和ID互相转换）"""
        df = self._load_traffic_df()
        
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
        if self._raw_data_cache is not None:
            return self._raw_data_cache

        result = {
            "sales": self._check_raw_sales(),
            "traffic": self._check_raw_traffic(),
            "promotion": self._check_raw_promotion(),
            "satellite": self._check_satellite(),
        }
        self._raw_data_cache = result
        return result
    
    def _check_raw_sales(self) -> Dict:
        """检查原始销量数据 - 使用shop_sales_stats.xlsx快速检查"""
        # 优先使用shop_sales_stats.xlsx快速检查（包含所有店铺所有月份的汇总数据）
        if self._load_shop_stats_df() is not None:
            try:
                df = self._load_shop_stats_df()
                assert df is not None
                shop_row = find_shop_row_in_stats(df, self.shop_name, self.shop_id)

                if shop_row.empty:
                    return {"available": False, "months": [], "reason": "店铺不在统计表中"}

                available_months = extract_positive_months_from_row(shop_row.iloc[0], df.columns)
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
        try:
            df = self._load_traffic_df()
            shop_df = df[df["store_name"] == self.shop_name]
            
            if shop_df.empty:
                return {"available": False, "months": [], "reason": "店铺无人流数据"}
            
            months = extract_traffic_months(shop_df["year_month"].dropna().unique().tolist())
            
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
                months = extract_promotion_months(df["month"].dropna().unique().tolist())
            elif "createdAt" in df.columns:
                month_series = pd.to_datetime(df["createdAt"], errors="coerce").dt.strftime("%Y%m")
                months = extract_promotion_months(month_series.dropna().unique().tolist())
            elif "created_at" in df.columns:
                month_series = pd.to_datetime(df["created_at"], errors="coerce").dt.strftime("%Y%m")
                months = extract_promotion_months(month_series.dropna().unique().tolist())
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
        
        # 检查销量数据（JSON + Parquet）
        sales_months = []
        if sales_dir.exists():
            sales_stems = [f.stem for f in sales_dir.glob(f"{self.shop_id}_*.json")]
            sales_months = collect_months_from_stems(
                sales_stems,
                extractor=extract_sales_month_from_stem,
            )
            sales_parquet = sales_dir / f"{self.shop_id}_sales.parquet"
            sales_parquet_exists = sales_parquet.exists()
        else:
            sales_parquet_exists = False
        
        # 检查促销数据（JSON + Parquet）
        promo_months = []
        if promo_dir.exists():
            promo_stems = [f.stem for f in promo_dir.glob(f"{self.shop_id}_*_promotion.json")]
            promo_months = collect_months_from_stems(
                promo_stems,
                extractor=extract_promotion_month_from_stem,
            )
            promo_parquet = promo_dir / f"{self.shop_id}_promotion.parquet"
            promo_parquet_exists = promo_parquet.exists()
        else:
            promo_parquet_exists = False
        
        return {
            "sales_json": build_processed_entry(
                months=sales_months,
                parquet_exists=sales_parquet_exists,
            ),
            "promotion_json": build_processed_entry(
                months=promo_months,
                parquet_exists=promo_parquet_exists,
            ),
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
        
        needed_months = compute_needed_months(
            train_months=TRAIN_MONTHS,
            predict_months=PREDICT_MONTHS,
            raw_sales_months=raw["sales"]["months"],
        )
        missing_sales, missing_promo = compute_missing_months(
            needed_months=needed_months,
            processed_sales_months=processed["sales_json"]["months"],
            promotion_available=raw["promotion"]["available"],
            processed_promotion_months=processed["promotion_json"]["months"],
        )
        return build_compare_report(
            shop_id=self.shop_id,
            shop_name=self.shop_name,
            raw=raw,
            processed=processed,
            missing_sales=missing_sales,
            missing_promo=missing_promo,
        )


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
    
    total_start = time.perf_counter()

    try:
        # 1. 初始化检查器
        t0 = time.perf_counter()
        checker = DataChecker(shop_name=shop_name, shop_id=shop_id)
        t1 = time.perf_counter()
        shop_id = checker.shop_id
        shop_name = checker.shop_name
        
        print(f"[data_check] 店铺: {shop_name} ({shop_id})")
        
        # 2. 生成对比报告
        t2 = time.perf_counter()
        report = checker.compare_and_report()
        t3 = time.perf_counter()
        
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
            t4 = time.perf_counter()
            has_traffic = report['raw']['traffic']['available']
            success = generate_sales_json(shop_name, shop_id, with_traffic=has_traffic)
            t5 = time.perf_counter()
            
            if success:
                print(f"[data_check] 数据生成完成")
                # 重新检查
                t6 = time.perf_counter()
                report = checker.compare_and_report()
                t7 = time.perf_counter()
                print(f"[data_check] 耗时统计: 解析店铺={(t1 - t0):.2f}s, 首次检查={(t3 - t2):.2f}s, 生成数据={(t5 - t4):.2f}s, 复查={(t7 - t6):.2f}s")
            else:
                print(f"[data_check] 数据生成失败")
                return {
                    "shop_id": shop_id,
                    "shop_name": shop_name,
                    "error": "数据生成失败"
                }
        else:
            print(f"\n[data_check] 数据完整，无需生成")
            print(f"[data_check] 耗时统计: 解析店铺={(t1 - t0):.2f}s, 数据检查={(t3 - t2):.2f}s")
        
        # 6. 返回结果
        print(f"\n[data_check] {report['recommendation']}")
        print(f"[data_check] 总耗时: {time.perf_counter() - total_start:.2f}s")
        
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
