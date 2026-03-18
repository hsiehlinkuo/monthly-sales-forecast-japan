# -*- coding: utf-8 -*-
"""
predict 节点的纯逻辑组件。
"""
from __future__ import annotations

from typing import Dict, List


def collect_same_month_reflections(reflections: Dict[str, Dict], month: str) -> List[Dict]:
    """
    收集与目标月份同月（不同年份）的反思记录。
    """
    month_num = month[4:]
    return [
        reflection
        for ref_month, reflection in reflections.items()
        if isinstance(ref_month, str) and len(ref_month) >= 6 and ref_month[4:] == month_num
    ]


def normalize_reasoning(reasoning) -> List:
    """
    将推理字段标准化为list。
    """
    if isinstance(reasoning, list):
        return reasoning
    if reasoning is None:
        return []
    return [reasoning]


def extract_prediction_fields(current_prediction) -> Dict:
    """
    从 dict/dataclass 风格的 current_prediction 中提取统一字段。
    """
    if current_prediction is None:
        return {}

    if isinstance(current_prediction, dict):
        return {
            "next_month": current_prediction.get("next_month"),
            "predicted_level": current_prediction.get("predicted_level"),
            "reasoning": normalize_reasoning(current_prediction.get("reasoning", [])),
        }

    return {
        "next_month": getattr(current_prediction, "next_month", None),
        "predicted_level": getattr(current_prediction, "predicted_level", None),
        "reasoning": normalize_reasoning(getattr(current_prediction, "reasoning", [])),
    }


def build_prediction_result_item(
    *,
    month: str,
    next_month: str,
    predicted_level,
    reasoning,
    actual_level,
    raw_response=None,
) -> Dict:
    """
    构建预测结果条目。
    """
    item = {
        "month": month,
        "next_month": next_month,
        "predicted_level": predicted_level,
        "reasoning": normalize_reasoning(reasoning),
        "actual_level": actual_level,
    }
    if raw_response is not None:
        item["raw_response"] = raw_response
    return item


def append_prediction_result(existing_results: List[Dict], new_result: Dict) -> List[Dict]:
    """
    复制并追加预测结果，避免原地修改状态。
    """
    updated = existing_results.copy()
    updated.append(new_result)
    return updated
