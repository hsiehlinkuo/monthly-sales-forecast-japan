# -*- coding: utf-8 -*-
"""
run.py 的纯逻辑组件（无外部工作流调用）。
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Tuple


def resolve_month_ranges(
    train_months_arg: List[str] | None,
    predict_months_arg: List[str] | None,
    default_train: List[str],
    default_predict: List[str],
) -> Tuple[List[str], List[str]]:
    """
    解析训练/预测月份，优先使用CLI参数，否则回落默认配置。
    """
    train_months = train_months_arg if train_months_arg else default_train
    predict_months = predict_months_arg if predict_months_arg else default_predict
    return train_months, predict_months


def build_report_payload(
    *,
    evaluation: Dict,
    shop_name: str,
    shop_id: str,
    report_time: str | None = None,
) -> Dict:
    """
    构建全年报告JSON结构。
    """
    final_report_time = report_time or datetime.now().isoformat()
    return {
        "report_time": final_report_time,
        "shop_id": shop_id,
        "shop_name": shop_name,
        "summary": {
            "train_samples": evaluation.get("train_metrics", {}).get("count", 0),
            "predict_samples": evaluation.get("predict_reflection_metrics", {}).get("count", 0),
            "train_qwk": evaluation.get("train_metrics", {}).get("qwk"),
            "train_accuracy": evaluation.get("train_metrics", {}).get("accuracy"),
            "predict_initial_qwk": evaluation.get("predict_initial_metrics", {}).get("qwk"),
            "predict_reflection_qwk": evaluation.get("predict_reflection_metrics", {}).get("qwk"),
        },
        "train_results": evaluation.get("train_results", []),
        "predict_results": {
            "initial": evaluation.get("predict_results_initial", []),
            "with_reflection": evaluation.get("predict_results_with_reflection", []),
        },
        "metrics": {
            "train": evaluation.get("train_metrics", {}),
            "predict_initial": evaluation.get("predict_initial_metrics", {}),
            "predict_with_reflection": evaluation.get("predict_reflection_metrics", {}),
        },
    }


def build_monthly_display_rows(
    *,
    report: Dict,
    evaluation: Dict,
    level_to_sales: Dict[int, int],
) -> List[Dict]:
    """
    构建逐月展示行（控制台输出）。
    """
    rows: List[Dict] = []
    initial_results = {r["month"]: r for r in report["predict_results"]["initial"]}
    reflection_results = {r["month"]: r for r in report["predict_results"]["with_reflection"]}
    sales_results = {r["month"]: r for r in evaluation.get("predict_results_with_sales", [])}

    all_months = sorted(set(initial_results.keys()) | set(reflection_results.keys()))
    for month in all_months:
        init = initial_results.get(month, {})
        refl = reflection_results.get(month, {})
        sales = sales_results.get(month, {})

        next_month = refl.get("next_month") or init.get("next_month", month)
        actual = init.get("actual_level") or refl.get("actual_level")
        init_pred = init.get("predicted_level", "-")
        refl_pred = refl.get("predicted_level")

        pred_sales = level_to_sales.get(refl_pred, 0) if refl_pred else 0
        real_sales = sales.get("actual_sales")
        pred_sales_str = f"{pred_sales:,}" if pred_sales else "-"
        real_sales_str = f"{real_sales:,}" if real_sales else "-"

        rows.append(
            {
                "month": month,
                "next_month": next_month,
                "init_pred": init_pred,
                "refl_pred": refl_pred,
                "actual": actual,
                "pred_sales_str": pred_sales_str,
                "real_sales_str": real_sales_str,
            }
        )
    return rows
