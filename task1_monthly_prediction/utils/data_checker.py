# -*- coding: utf-8 -*-
"""
数据检查兼容层（旧接口）

说明：
- 历史 `utils.data_checker.DataChecker` API 仍保留；
- 内部复用 `nodes.data_check.DataChecker` 的新实现，避免双份逻辑漂移。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List

import pandas as pd

try:
    from config import DATA_ROOT, PROMOTION_CSV, TRAFFIC_CSV, PROCESSED_DATA_DIR
    from nodes.data_check import DataChecker as NodeDataChecker, generate_sales_json
except ModuleNotFoundError:
    from task1_monthly_prediction.config import (
        DATA_ROOT,
        PROMOTION_CSV,
        TRAFFIC_CSV,
        PROCESSED_DATA_DIR,
    )
    from task1_monthly_prediction.nodes.data_check import (
        DataChecker as NodeDataChecker,
        generate_sales_json,
    )


class DataChecker:
    """兼容旧版数据检查器接口。"""

    def __init__(self, shop_id: str = None, shop_name: str = None):
        if not shop_id and not shop_name:
            raise ValueError("必须提供 shop_id 或 shop_name")

        self._checker = NodeDataChecker(shop_name=shop_name, shop_id=shop_id)
        self.shop_id = self._checker.shop_id
        self.shop_name = self._checker.shop_name

        self.processed_dir = PROCESSED_DATA_DIR / f"shop_{self.shop_id}"
        self.sales_dir = self.processed_dir / "sales"
        self.promotion_dir = self.processed_dir / "promotion"
        self.scripts_dir = DATA_ROOT / "scripts"

    def _check_traffic_csv_exists(self) -> bool:
        return TRAFFIC_CSV.exists()

    def _detect_sales_has_traffic(self) -> bool:
        """
        兼容字段：检查销量数据中是否带人流字段。
        """
        if self.sales_dir.exists():
            for f in self.sales_dir.glob(f"{self.shop_id}_*.json"):
                try:
                    with open(f, "r", encoding="utf-8") as fp:
                        data = json.load(fp)
                    if "surrounding crowd flow volume in current month" in data:
                        return True
                except Exception:
                    continue
        parquet_path = self.sales_dir / f"{self.shop_id}_sales.parquet"
        if parquet_path.exists():
            try:
                df = pd.read_parquet(parquet_path, columns=["payload_json"])
                for payload in df["payload_json"].tolist():
                    obj = json.loads(payload) if isinstance(payload, str) else payload
                    if isinstance(obj, dict) and "surrounding crowd flow volume in current month" in obj:
                        return True
            except Exception:
                pass
        return False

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
        return {
            "sales": {
                "exists": processed["sales_json"]["available"],
                "months": processed["sales_json"]["months"],
                "has_traffic": self._detect_sales_has_traffic(),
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
        兼容行为：按缺失情况触发生成脚本。
        """
        raw = self.check_raw_data()
        processed = self.check_processed_data()
        missing = self.find_missing_months()

        result = {"sales": False, "promotion": False}

        need_generate_sales = force or len(missing["sales"]) > 0 or not processed["sales"]["exists"]
        if need_generate_sales and raw["sales"]["exists"]:
            print(f"[DataChecker] 为店铺 {self.shop_name} ({self.shop_id}) 生成销量JSON...")
            # 优先复用新实现入口（会自动选择带/不带人流脚本）
            result["sales"] = generate_sales_json(
                shop_name=self.shop_name,
                shop_id=self.shop_id,
                with_traffic=bool(raw["traffic"]["has_shop"]),
            )

        need_generate_promo = force or len(missing["promotion"]) > 0
        if need_generate_promo and raw["promotion"]["has_shop"]:
            print(f"[DataChecker] 为店铺 {self.shop_name} ({self.shop_id}) 生成促销JSON...")
            result["promotion"] = self._run_script("generate_promotion_json.py")

        return result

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

        print(f"\n已处理数据检查:")
        print(f"  - 销量JSON: {'✓' if processed['sales']['exists'] else '✗'} ({len(processed['sales']['months'])} 个月)")
        print(f"  - 含人流数据: {'✓' if processed['sales']['has_traffic'] else '✗'}")
        print(f"  - 促销JSON: {'✓' if processed['promotion']['exists'] else '✗'} ({len(processed['promotion']['months'])} 个月)")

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
