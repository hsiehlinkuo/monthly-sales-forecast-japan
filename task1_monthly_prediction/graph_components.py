# -*- coding: utf-8 -*-
"""
graph.py 的纯逻辑组件（无LangGraph依赖）。
"""
from __future__ import annotations

from typing import Dict, List, Literal, Optional

try:
    from parallel_components import build_predict_initial_item
    from state import GraphState
except ModuleNotFoundError:
    from task1_monthly_prediction.parallel_components import build_predict_initial_item
    from task1_monthly_prediction.state import GraphState


def route_after_check_data(state: GraphState) -> Literal["prepare_data", "evaluate"]:
    """
    数据检查后路由：
    - 有错误：直接进入评估收尾
    - 无错误：进入数据准备
    """
    if state.get("error"):
        return "evaluate"
    return "prepare_data"


def route_after_predict(state: GraphState) -> Literal["reflect", "save_initial_prediction"]:
    """
    初始预测后路由：
    - 训练阶段：进入反思
    - 预测阶段：先保存初始预测
    """
    if state.get("current_phase") == "train":
        return "reflect"
    return "save_initial_prediction"


def route_should_continue_training(state: GraphState) -> Literal["load_month", "switch_to_predict"]:
    if state.get("error"):
        return "switch_to_predict"
    current_index = state.get("current_month_index", 0)
    train_months = state.get("train_months", [])
    if current_index < len(train_months):
        return "load_month"
    return "switch_to_predict"


def route_should_continue_predicting(state: GraphState) -> Literal["load_month", "evaluate"]:
    if state.get("error"):
        return "evaluate"
    current_index = state.get("current_month_index", 0)
    predict_months = state.get("predict_months", [])
    if current_index < len(predict_months):
        return "load_month"
    return "evaluate"


def route_after_increment(state: GraphState) -> Literal["load_month", "switch_to_predict", "evaluate"]:
    """
    增加月份索引后的统一路由。
    """
    phase = state.get("current_phase", "train")
    if phase == "train":
        return route_should_continue_training(state)
    return route_should_continue_predicting(state)


def build_phase_switch_update() -> Dict[str, object]:
    """
    切换到预测阶段时写回的状态更新。
    """
    return {
        "current_phase": "predict",
        "current_month_index": 0,
    }


def build_saved_initial_prediction_state(state: GraphState) -> Dict[str, List[Dict]]:
    """
    构建并追加预测阶段初始预测结果。
    """
    prediction = state.get("current_prediction")
    month_data = state.get("current_month_data")

    result = build_predict_initial_item(month_data, prediction)
    if not result:
        return {}

    updated = state.get("predict_results_initial", []).copy()
    updated.append(result)
    return {"predict_results_initial": updated}


def describe_after_increment(phase: str, route: str, total_months: int) -> str:
    """
    生成增量路由的日志文本（便于保持graph.py日志简洁）。
    """
    if phase == "train":
        if route == "load_month":
            return "继续训练"
        return "训练完成，切换到预测"
    if route == "load_month":
        return "继续预测"
    return "预测完成，开始评估"
