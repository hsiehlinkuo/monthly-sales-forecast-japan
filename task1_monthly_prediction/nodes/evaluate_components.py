# -*- coding: utf-8 -*-
"""
evaluate 节点的纯逻辑组件。
"""
from __future__ import annotations

from typing import Callable, Dict, List, Optional

import numpy as np


def add_sales_conversion(results: List[Dict], level_to_sales: Dict[int, int]) -> List[Dict]:
    """
    为结果补充基于等级映射的销售额字段（无真实销售额查询）。
    """
    converted = []
    for r in results:
        item = {
            "month": r.get("month"),
            "next_month": r.get("next_month", ""),
            "predicted_level": r.get("predicted_level"),
            "actual_level": r.get("actual_level"),
            "predicted_sales": level_to_sales.get(r.get("predicted_level"), 0),
            "actual_sales": level_to_sales.get(r.get("actual_level"), 0)
            if r.get("actual_level")
            else None,
        }
        converted.append(item)
    return converted


def add_real_sales_amounts_with_lookup(
    results: List[Dict],
    *,
    get_real_sales_amount_fn: Callable[[str], Optional[float]],
    level_to_sales: Dict[int, int],
) -> List[Dict]:
    """
    为结果补充真实销售额字段（通过lookup函数查询）。
    """
    converted = []
    for r in results:
        next_month = r.get("next_month", "")
        predicted_level = r.get("predicted_level")
        actual_level = r.get("actual_level")

        real_sales = get_real_sales_amount_fn(next_month) if next_month else None
        item = {
            "month": r.get("month"),
            "next_month": next_month,
            "predicted_level": predicted_level,
            "actual_level": actual_level,
            "predicted_sales": level_to_sales.get(predicted_level, 0) if predicted_level else 0,
            "actual_sales": real_sales,
            "actual_sales_from_level": level_to_sales.get(actual_level, 0)
            if actual_level
            else None,
        }
        converted.append(item)
    return converted


def quadratic_weighted_kappa(
    y_true,
    y_pred,
    min_rating: int,
    max_rating: int,
) -> float:
    """
    计算Quadratic Weighted Kappa。
    """
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    num_ratings = max_rating - min_rating + 1

    conf_mat = np.zeros((num_ratings, num_ratings))
    for t, p in zip(y_true, y_pred):
        conf_mat[int(t) - min_rating, int(p) - min_rating] += 1

    weights = np.zeros((num_ratings, num_ratings))
    for i in range(num_ratings):
        for j in range(num_ratings):
            weights[i, j] = ((i - j) ** 2) / ((num_ratings - 1) ** 2)

    expected = np.outer(np.sum(conf_mat, axis=1), np.sum(conf_mat, axis=0)) / np.sum(conf_mat)
    num = np.sum(weights * conf_mat)
    den = np.sum(weights * expected)
    if den == 0:
        return 1.0
    return float(1 - (num / den))


def calculate_level_metrics(results: List[Dict]) -> Dict:
    """
    计算基于等级的评估指标。
    """
    if not results:
        return {}

    predictions = []
    actuals = []
    for r in results:
        pred = r.get("predicted_level")
        actual = r.get("actual_level")
        if pred is not None and actual is not None:
            predictions.append(pred)
            actuals.append(actual)

    if not predictions:
        return {}

    predictions_arr = np.array(predictions)
    actuals_arr = np.array(actuals)

    qwk = quadratic_weighted_kappa(actuals_arr, predictions_arr, 1, 20)
    accuracy = np.mean(predictions_arr == actuals_arr)
    mae = np.mean(np.abs(predictions_arr - actuals_arr))
    mape = np.mean(np.abs((predictions_arr - actuals_arr) / actuals_arr)) * 100
    wmape = np.sum(np.abs(predictions_arr - actuals_arr)) / np.sum(actuals_arr) * 100

    return {
        "count": len(predictions_arr),
        "qwk": round(float(qwk), 4),
        "accuracy": round(float(accuracy), 4),
        "mae": round(float(mae), 4),
        "mape": round(float(mape), 2),
        "wmape": round(float(wmape), 2),
    }


def calculate_sales_metrics_with_lookup(
    results: List[Dict],
    *,
    get_real_sales_amount_fn: Callable[[str], Optional[float]],
    level_to_sales: Dict[int, int],
) -> Dict:
    """
    计算基于真实销售额的评估指标。
    """
    if not results:
        return {}

    predicted_sales_list = []
    actual_sales_list = []
    predicted_levels = []
    actual_levels = []

    for r in results:
        pred_level = r.get("predicted_level")
        actual_level = r.get("actual_level")
        next_month = r.get("next_month", "")
        if pred_level is None or actual_level is None or not next_month:
            continue

        pred_sales = level_to_sales.get(pred_level, 0)
        real_sales = get_real_sales_amount_fn(next_month)

        if pred_sales and real_sales:
            predicted_sales_list.append(pred_sales)
            actual_sales_list.append(real_sales)
            predicted_levels.append(pred_level)
            actual_levels.append(actual_level)

    if not predicted_sales_list:
        return {}

    predicted_sales = np.array(predicted_sales_list)
    actual_sales = np.array(actual_sales_list)
    predicted_levels_arr = np.array(predicted_levels)
    actual_levels_arr = np.array(actual_levels)

    qwk = quadratic_weighted_kappa(actual_levels_arr, predicted_levels_arr, 1, 20)
    accuracy = np.mean(predicted_levels_arr == actual_levels_arr)
    mae = np.mean(np.abs(predicted_sales - actual_sales))
    mape = np.mean(np.abs((predicted_sales - actual_sales) / actual_sales)) * 100
    wmape = np.sum(np.abs(predicted_sales - actual_sales)) / np.sum(actual_sales) * 100

    return {
        "count": len(predicted_sales),
        "qwk": round(float(qwk), 4),
        "accuracy": round(float(accuracy), 4),
        "mae": round(float(mae), 2),
        "mape": round(float(mape), 2),
        "wmape": round(float(wmape), 2),
    }


def build_evaluation_payload(
    *,
    shop_id: str,
    shop_name: str,
    train_results: List[Dict],
    predict_initial: List[Dict],
    predict_with_reflection: List[Dict],
    predict_with_sales: List[Dict],
    train_metrics_level: Dict,
    initial_metrics_level: Dict,
    reflection_metrics_level: Dict,
    initial_metrics_sales: Dict,
    reflection_metrics_sales: Dict,
) -> Dict:
    """
    组装最终evaluation字典。
    """
    return {
        "shop_id": shop_id,
        "shop_name": shop_name,
        "train_metrics": train_metrics_level,
        "predict_initial_metrics": initial_metrics_sales,
        "predict_reflection_metrics": reflection_metrics_sales,
        "predict_initial_metrics_level": initial_metrics_level,
        "predict_reflection_metrics_level": reflection_metrics_level,
        "train_results": train_results,
        "predict_results_initial": predict_initial,
        "predict_results_with_reflection": predict_with_reflection,
        "predict_results_with_sales": predict_with_sales,
    }
