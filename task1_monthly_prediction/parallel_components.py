# -*- coding: utf-8 -*-
"""
parallel_training 的通用纯逻辑组件。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional


def calc_api_workers(max_workers: int, api_limit: int = 2) -> int:
    """
    计算LLM/API阶段并发度，至少为1，且不超过api_limit。
    """
    return max(1, min(max_workers, api_limit))


def extract_stage_metrics(result: Any) -> Dict[str, Any]:
    """
    从阶段返回值提取统一metrics。
    """
    metrics: Dict[str, Any] = {}
    if isinstance(result, dict):
        metrics["dict_keys"] = list(result.keys())
        metrics["size"] = len(result)
    elif isinstance(result, list):
        metrics["size"] = len(result)
    elif isinstance(result, tuple):
        metrics["size"] = len(result)
    return metrics


def build_predict_initial_item(
    month_data: Optional[Dict[str, Any]],
    prediction: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    构建预测阶段的单月初始结果条目。
    """
    if not month_data or not prediction:
        return None
    return {
        "month": month_data["month"],
        "next_month": prediction.get("next_month", month_data["month"]),
        "predicted_level": prediction.get("predicted_level"),
        "reasoning": prediction.get("reasoning", []),
        "actual_level": month_data.get("actual_level"),
    }


def order_results_by_month(months: Iterable[str], results_by_month: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    按给定月份顺序稳定输出结果。
    """
    return [results_by_month[m] for m in months if m in results_by_month]


def filter_months_present(months: Iterable[str], *data_maps: Dict[str, Any]) -> List[str]:
    """
    返回在所有给定映射中都存在的月份（保持输入顺序）。
    """
    result: List[str] = []
    for month in months:
        if all(month in data_map for data_map in data_maps):
            result.append(month)
    return result


def pick_last_or_none(items: List[Any]) -> Optional[Any]:
    """
    取列表最后一项；空列表返回None。
    """
    return items[-1] if items else None


def normalize_dict_result(result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    将可选dict结果标准化为dict。
    """
    return result or {}


def build_parallel_run_params(
    *,
    shop_name: Optional[str],
    shop_id: Optional[str],
    train_months: Optional[List[str]],
    predict_months: Optional[List[str]],
    skip_train: bool,
    max_workers: int,
    input_code: Optional[str] = None,
    pipeline_name: str = "parallel_train_reflect_seq_predict_parallel",
) -> Dict[str, Any]:
    """
    组装并行执行run参数快照。
    """
    return {
        "shop_name": shop_name,
        "shop_id": shop_id,
        "train_months": train_months,
        "predict_months": predict_months,
        "skip_train": skip_train,
        "max_workers": max_workers,
        "input_code": input_code,
        "pipeline": pipeline_name,
    }


def apply_pipeline_inputs(
    state: Dict[str, Any],
    *,
    train_months: Optional[List[str]],
    predict_months: Optional[List[str]],
    skip_train: bool,
    input_code: Optional[str] = None,
) -> Dict[str, Any]:
    """
    将运行时输入覆盖到state，返回同一个state对象。
    """
    if skip_train:
        state["train_months"] = []
    elif train_months:
        state["train_months"] = train_months

    if predict_months:
        state["predict_months"] = predict_months

    if input_code is not None:
        state["input_code"] = input_code

    return state
