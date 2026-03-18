# -*- coding: utf-8 -*-
"""
LangGraph 图定义

这是整个工作流的核心：定义节点、边、条件分支。

工作流程：
1. check_data: 检查数据可用性，自动生成缺失的JSON
2. prepare_data: 准备数据
3. load_month: 加载月份数据
4. predict_initial: 初始预测
5. reflect: 反思（训练阶段）
6. check_next: 检查是否还有月份
7. switch_phase: 切换到预测阶段
8. predict_with_reflection: 反思后预测
9. evaluate: 评估结果
"""
from typing import Literal
from langgraph.graph import StateGraph, END

try:
    from state import GraphState
    from nodes import (
        check_and_prepare_data,
        prepare_data,
        load_month_data,
        predict_initial,
        predict_with_reflection,
        reflect_on_prediction,
        evaluate_results,
    )
    from graph_components import (
        build_phase_switch_update,
        build_saved_initial_prediction_state,
        describe_after_increment,
        route_after_check_data,
        route_after_increment,
        route_after_predict,
        route_should_continue_predicting,
        route_should_continue_training,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState
    from task1_monthly_prediction.nodes import (
        check_and_prepare_data,
        prepare_data,
        load_month_data,
        predict_initial,
        predict_with_reflection,
        reflect_on_prediction,
        evaluate_results,
    )
    from task1_monthly_prediction.graph_components import (
        build_phase_switch_update,
        build_saved_initial_prediction_state,
        describe_after_increment,
        route_after_check_data,
        route_after_increment,
        route_after_predict,
        route_should_continue_predicting,
        route_should_continue_training,
    )


def should_continue_training(state: GraphState) -> Literal["load_month", "switch_to_predict"]:
    """
    条件边：检查是否继续训练
    
    如果还有训练月份，继续加载下一个月份
    否则切换到预测阶段
    """
    return route_should_continue_training(state)


def should_continue_predicting(state: GraphState) -> Literal["load_month", "evaluate"]:
    """
    条件边：检查是否继续预测
    """
    return route_should_continue_predicting(state)


def increment_month_index(state: GraphState) -> dict:
    """辅助节点：增加月份索引"""
    return {"current_month_index": state.get("current_month_index", 0) + 1}


def switch_to_predict_phase(state: GraphState) -> dict:
    """辅助节点：切换到预测阶段"""
    print(f"\n{'='*50}")
    print(f"[switch_phase] 切换到预测阶段")
    print(f"{'='*50}")
    return build_phase_switch_update()


def save_initial_prediction(state: GraphState) -> dict:
    """辅助节点：保存初始预测结果（预测阶段）"""
    return build_saved_initial_prediction_state(state)


def build_graph() -> StateGraph:
    """
    构建LangGraph工作流图
    
    图结构：
    
    START
      │
      ▼
    check_data (检查数据，自动启动py转化缺失的JSON)
      │
      ▼ (如果有错误则直接结束)
    prepare_data
      │
      ▼
    ┌─► load_month ◄─────────────────┐
    │     │                          │
    │     ▼                          │
    │   predict_initial              │
    │     │                          │
    │     ▼                          │
    │   reflect (训练阶段)            │
    │     │                          │
    │     ▼                          │
    │   increment_index              │
    │     │                          │
    │     ▼                          │
    │   should_continue_training ────┘
    │     │ (完成训练)
    │     ▼
    │   switch_to_predict
    │     │
    │     ▼
    └─► load_month (预测阶段) ◄───────┐
          │                          │
          ▼                          │
        predict_initial              │
          │                          │
          ▼                          │
        save_initial_prediction      │
          │                          │
          ▼                          │
        predict_with_reflection      │
          │                          │
          ▼                          │
        increment_index              │
          │                          │
          ▼                          │
        should_continue_predicting ──┘
          │ (完成预测)
          ▼
        evaluate
          │
          ▼
        END
    """
    
    # 创建图
    workflow = StateGraph(GraphState)
    
    # ===== 添加节点 =====
    workflow.add_node("check_data", check_and_prepare_data)
    workflow.add_node("prepare_data", prepare_data)
    workflow.add_node("load_month", load_month_data)
    workflow.add_node("predict_initial", predict_initial)
    workflow.add_node("reflect", reflect_on_prediction)
    workflow.add_node("increment_index", increment_month_index)
    workflow.add_node("switch_to_predict", switch_to_predict_phase)
    workflow.add_node("save_initial_prediction", save_initial_prediction)
    workflow.add_node("predict_with_reflection", predict_with_reflection)
    workflow.add_node("evaluate", evaluate_results)
    
    # ===== 设置入口 =====
    workflow.set_entry_point("check_data")
    
    # ===== 添加边 =====
    
    # 数据检查后的条件分支
    def after_check_data(state: GraphState) -> Literal["prepare_data", "evaluate"]:
        """数据检查后：如果有错误则直接评估（结束），否则继续准备数据"""
        route = route_after_check_data(state)
        if route == "evaluate":
            print(f"[after_check_data] 数据检查失败，跳转到评估")
        return route
    
    workflow.add_conditional_edges(
        "check_data",
        after_check_data,
        {
            "prepare_data": "prepare_data",
            "evaluate": "evaluate",
        }
    )
    
    # 数据准备 -> 加载月份
    workflow.add_edge("prepare_data", "load_month")
    
    # 加载月份 -> 初始预测
    workflow.add_edge("load_month", "predict_initial")
    
    # 初始预测后的分支（根据阶段）
    def after_predict(state: GraphState) -> Literal["reflect", "save_initial_prediction"]:
        return route_after_predict(state)
    
    workflow.add_conditional_edges(
        "predict_initial",
        after_predict,
        {
            "reflect": "reflect",
            "save_initial_prediction": "save_initial_prediction",
        }
    )
    
    # 训练阶段：反思 -> 增加索引
    workflow.add_edge("reflect", "increment_index")
    
    # 增加索引后检查是否继续（根据阶段）
    def after_increment(state: GraphState) -> Literal["load_month", "switch_to_predict", "evaluate"]:
        phase = state.get("current_phase", "train")
        current_index = state.get("current_month_index", 0)
        
        print(f"[after_increment] 阶段: {phase}, 索引: {current_index}")
        total_months = len(state.get("train_months", [])) if phase == "train" else len(state.get("predict_months", []))
        label = "训练月份总数" if phase == "train" else "预测月份总数"
        print(f"[after_increment] {label}: {total_months}")

        route = route_after_increment(state)
        print(f"[after_increment] {describe_after_increment(phase, route, total_months)}")
        return route
    
    workflow.add_conditional_edges(
        "increment_index",
        after_increment,
        {
            "load_month": "load_month",
            "switch_to_predict": "switch_to_predict",
            "evaluate": "evaluate",
        }
    )
    
    # 切换阶段 -> 加载月份
    workflow.add_edge("switch_to_predict", "load_month")
    
    # 预测阶段：保存初始预测 -> 反思后预测
    workflow.add_edge("save_initial_prediction", "predict_with_reflection")
    
    # 预测阶段：反思后预测 -> 增加索引
    workflow.add_edge("predict_with_reflection", "increment_index")
    
    # 评估 -> 结束
    workflow.add_edge("evaluate", END)
    
    return workflow


def create_app():
    """创建可执行的应用"""
    workflow = build_graph()
    return workflow.compile()
