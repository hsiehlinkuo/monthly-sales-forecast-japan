# -*- coding: utf-8 -*-
"""
reflect 节点的纯逻辑组件。
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple


def normalize_predicted_level(predicted_level):
    """
    预测值为空时归一化为0（用于触发错误反思路径）。
    """
    return 0 if predicted_level is None else predicted_level


def extract_prediction_context(prediction: Any) -> Dict[str, Any]:
    """
    从 current_prediction（dict/对象）中提取反思所需字段。
    """
    if prediction is None:
        return {
            "next_month": None,
            "predicted_level": None,
            "raw_response": {},
            "reasoning": [],
        }

    if isinstance(prediction, dict):
        next_month = prediction.get("next_month") or prediction.get("month")
        raw_response = prediction.get("raw_response", {}) or {}
        reasoning = prediction.get("reasoning", []) or []
        if not isinstance(reasoning, list):
            reasoning = [reasoning]
        return {
            "next_month": next_month,
            "predicted_level": prediction.get("predicted_level"),
            "raw_response": raw_response,
            "reasoning": reasoning,
        }

    next_month = getattr(prediction, "next_month", None) or getattr(prediction, "month", None)
    raw_response = getattr(prediction, "raw_response", {}) or {}
    reasoning = getattr(prediction, "reasoning", []) or []
    if not isinstance(reasoning, list):
        reasoning = [reasoning]
    return {
        "next_month": next_month,
        "predicted_level": getattr(prediction, "predicted_level", None),
        "raw_response": raw_response,
        "reasoning": reasoning,
    }


def calculate_error_and_correctness(predicted_level: int, actual_level: int) -> Tuple[int, bool]:
    """
    计算误差与是否预测正确。
    """
    error = predicted_level - actual_level
    is_correct = error == 0 and predicted_level != 0
    return error, is_correct


def build_reflection_record(
    *,
    next_month: str,
    actual_level: int,
    predicted_level: int,
    error: int,
    is_correct: bool,
    llm_result: Dict,
    original_reasoning: List,
) -> Dict:
    """
    构建符合 reflection_sample.json 的反思记录结构。
    """
    if is_correct:
        return {
            "next month": str(next_month),
            "actual sales level in the next month": actual_level,
            "previous prediction": {
                "next month": str(next_month),
                "sales level in the next month": predicted_level,
            },
            "relative error": 0,
            "why wrong": "accurate estimate",
            "revision process": "accurate estimate",
            "revised reasoning": {
                "reasoning of the sales in the next month": original_reasoning,
                "next month": str(next_month),
                "sales level in the next month": actual_level,
            },
        }

    revision_process = llm_result.get("revision process", "")
    if isinstance(revision_process, list):
        revision_process = " ".join(revision_process)

    revised_reasoning = llm_result.get("revised reasoning", {})
    if not isinstance(revised_reasoning, dict):
        revised_reasoning = {}

    reasoning_list = revised_reasoning.get(
        "reasoning of the sales in the next month",
        revised_reasoning.get("reasoning", []),
    )
    if not isinstance(reasoning_list, list):
        reasoning_list = [str(reasoning_list)] if reasoning_list else []

    return {
        "next month": str(next_month),
        "actual sales level in the next month": actual_level,
        "previous prediction": {
            "next month": str(next_month),
            "sales level in the next month": predicted_level,
        },
        "relative error": error,
        "why wrong": llm_result.get("why wrong", "unknown"),
        "revision process": revision_process,
        "revised reasoning": {
            "reasoning of the sales in the next month": reasoning_list,
            "next month": str(next_month),
            "sales level in the next month": actual_level,
        },
    }


def build_train_result(
    *,
    month: str,
    next_month: str,
    predicted_level: int,
    actual_level: int,
    error: int,
    is_correct: bool,
) -> Dict:
    """
    组装训练阶段结果项。
    """
    return {
        "month": month,
        "next_month": next_month,
        "predicted_level": predicted_level,
        "actual_level": actual_level,
        "error": error,
        "is_correct": is_correct,
    }


def build_reflect_state_update(
    *,
    current_reflections: Dict,
    month: str,
    reflection: Dict,
    current_train_results: List[Dict],
    train_result: Dict,
) -> Dict:
    """
    组装 reflect 节点返回的状态增量。
    """
    updated_reflections = current_reflections.copy()
    updated_reflections[month] = reflection

    updated_train_results = current_train_results.copy()
    updated_train_results.append(train_result)

    return {
        "reflections": updated_reflections,
        "train_results": updated_train_results,
    }
