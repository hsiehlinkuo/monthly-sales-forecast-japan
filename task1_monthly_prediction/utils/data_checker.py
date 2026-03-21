# -*- coding: utf-8 -*-
"""
数据检查兼容层（旧接口）

说明：
- 历史 `utils.data_checker.DataChecker` API 仍保留；
- 内部复用标准化月度总表，不再依赖小 JSON / 小 parquet。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Dict, List

try:
    from config import DATA_ROOT, PROMOTION_CSV, TRAFFIC_CSV
    from nodes.data_check import DataChecker as NodeDataChecker
    from utils.monthly_feature_store import MONTHLY_FEATURE_TABLE_PATH, MonthlyFeatureStore
except ModuleNotFoundError:
    from task1_monthly_prediction.config import (
        DATA_ROOT,
        PROMOTION_CSV,
        TRAFFIC_CSV,
    )
    from task1_monthly_prediction.nodes.data_check import DataChecker as NodeDataChecker
    from task1_monthly_prediction.utils.monthly_feature_store import (
        MONTHLY_FEATURE_TABLE_PATH,
        MonthlyFeatureStore,
    )


class DataChecker:
    """兼容旧版数据检查器接口。"""

    def __init__(self, shop_id: str = None, shop_name: str = None):
        if not shop_id and not shop_name:
            raise ValueError("必须提供 shop_id 或 shop_name")

        self._checker = NodeDataChecker(shop_name=shop_name, shop_id=shop_id)
        self.shop_id = self._checker.shop_id
        self.shop_name = self._checker.shop_name

        self.scripts_dir = DATA_ROOT / "scripts"

    def _check_traffic_csv_exists(self) -> bool:
        return TRAFFIC_CSV.exists()

    def check_raw_data(self) -> Dict[str, object]:
        """
        兼容旧格式：
        {
          "sales": {"exists": bool, "months": [...]},
          "traffic": {"exists": bool, "has_shop": bool},
          "satellite": {"exists": bool},
          "promotion": {"exists": bool, "has_shop": bool},
        }
        """
        raw = self._checker.check_raw_data()
        return {
            "sales": {
                "exists": raw["sales"]["available"],
                "months": raw["sales"]["months"],
            },
            "traffic": {
                "exists": self._check_traffic_csv_exists(),
                "has_shop": raw["traffic"]["available"],
            },
            "satellite": {
                "exists": raw["satellite"]["available"],
            },
            "promotion": {
                "exists": PROMOTION_CSV.exists(),
                "has_shop": raw["promotion"]["available"],
            },
        }

    def check_processed_data(self) -> Dict[str, object]:
        """
        兼容旧格式：
        {
          "sales": {"exists": bool, "months": [...], "has_traffic": bool},
          "promotion": {"exists": bool, "months": [...]},
        }
        """
        processed = self._checker.check_processed_data()
        availability = MonthlyFeatureStore.get_shop_availability(self.shop_id)
        return {
            "sales": {
                "exists": processed["sales_json"]["available"],
                "months": processed["sales_json"]["months"],
                "has_traffic": availability.has_traffic,
            },
            "promotion": {
                "exists": processed["promotion_json"]["available"],
                "months": processed["promotion_json"]["months"],
            },
        }

    def find_missing_months(self) -> Dict[str, List[str]]:
        report = self._checker.compare_and_report()
        return {
            "sales": report["missing"]["sales_json"],
            "promotion": report["missing"]["promotion_json"],
        }

    def _run_script(self, script_name: str) -> bool:
        script = self.scripts_dir / script_name
        if not script.exists():
            print(f"[DataChecker] 脚本不存在: {script}")
            return False
        try:
            cmd = [sys.executable, str(script), "--shop-id", self.shop_id]
            subprocess.run(cmd, check=True, cwd=str(self.scripts_dir))
            return True
        except subprocess.CalledProcessError as e:
            print(f"[DataChecker] 脚本执行失败 {script_name}: {e}")
            return False

    def generate_missing_data(self, force: bool = False) -> Dict[str, bool]:
        """
        显式全量重建标准化月度总表。
        """
        if not force and MONTHLY_FEATURE_TABLE_PATH.exists():
            missing = self.find_missing_months()
            if not missing["sales"] and not missing["promotion"]:
                return {"monthly_feature_table": True}

        ok = self._run_script("build_task1_monthly_feature_table.py")
        if ok:
            MonthlyFeatureStore.load_df(force_reload=True)
        return {"monthly_feature_table": ok}

    def ensure_data_ready(self) -> Dict[str, object]:
        """
        返回兼容状态结构：
        {
          "shop_id": str,
          "shop_name": str,
          "has_satellite": bool,
          "has_traffic": bool,
          "has_promotion": bool,
          "available_months": List[str],
          "status": "ready" | "partial" | "no_data",
        }
        """
        print(f"\n{'='*50}")
        print(f"[DataChecker] 检查店铺数据: {self.shop_name} ({self.shop_id})")
        print(f"{'='*50}")

        raw = self.check_raw_data()
        processed = self.check_processed_data()
        missing = self.find_missing_months()

        print(f"\n原始数据检查:")
        print(f"  - 销量Excel: {'✓' if raw['sales']['exists'] else '✗'} ({len(raw['sales']['months'])} 个月)")
        print(f"  - 人流CSV: {'✓' if raw['traffic']['has_shop'] else '✗'}")
        print(f"  - 卫星图像: {'✓' if raw['satellite']['exists'] else '✗'}")
        print(f"  - 促销CSV: {'✓' if raw['promotion']['has_shop'] else '✗'}")

        print(f"\n标准化总表检查:")
        print(f"  - 销量月度特征: {'✓' if processed['sales']['exists'] else '✗'} ({len(processed['sales']['months'])} 个月)")
        print(f"  - 含人流数据: {'✓' if processed['sales']['has_traffic'] else '✗'}")
        print(f"  - 促销有效月份: {'✓' if processed['promotion']['exists'] else '✗'} ({len(processed['promotion']['months'])} 个月)")

        if not raw["sales"]["exists"]:
            status = "no_data"
        elif missing["sales"] or not processed["sales"]["exists"]:
            status = "partial"
        else:
            status = "ready"

        result = {
            "shop_id": self.shop_id,
            "shop_name": self.shop_name,
            "has_satellite": bool(raw["satellite"]["exists"]),
            "has_traffic": bool(processed["sales"]["has_traffic"]),
            "has_promotion": bool(processed["promotion"]["exists"]),
            "available_months": list(processed["sales"]["months"]),
            "status": status,
        }

        print(f"\n状态: {status}")
        return result
