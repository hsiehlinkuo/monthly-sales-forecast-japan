# -*- coding: utf-8 -*-
"""
LangGraph 状态定义

这是整个工作流的核心：定义在各节点之间传递的状态数据结构。
LangGraph的状态是一个TypedDict，每个节点可以读取和更新状态。
"""
from typing import TypedDict, List, Dict, Optional, Literal

try:
    from config import TRAIN_MONTHS, PREDICT_MONTHS
except ModuleNotFoundError:
    from task1_monthly_prediction.config import TRAIN_MONTHS, PREDICT_MONTHS


class ShopData(TypedDict):
    """店铺基础信息"""
    shop_id: str
    shop_name: str
    has_satellite: bool      # 是否有卫星图像
    has_traffic: bool        # 是否有人流数据
    has_promotion: bool      # 是否有促销数据
    prompt_type: str         # 选择的Prompt类型（输入11/12/22/32/42/52）
    input_code: Optional[str]  # 前端指定的数据/Prompt选择码


class MonthData(TypedDict):
    """单月数据"""
    month: str                          # YYYYMM
    sales_json: Dict                    # 销量JSON数据
    promotion_json: Optional[Dict]      # 促销JSON数据（可选）
    trend: str                          # 趋势（upward/fluctuating/downward）
    actual_level: Optional[int]         # 真实销售等级（训练时有，预测时无）
    prompt_type: str                    # 该月份使用的Prompt类型
    input_code: Optional[str]           # 本次运行使用的选择码


class PredictionResult(TypedDict):
    """预测结果"""
    month: str                          # 数据来源月份
    next_month: str                     # 预测的目标月份（下月）
    predicted_level: int                # 预测的销售等级
    reasoning: List[str]                # 推理过程
    raw_response: Optional[Dict]        # 原始LLM响应


class ReflectionRecord(TypedDict):
    """
    反思记录 - 严格按照原始要求的格式
    
    对应 reflection_sample.json 的结构:
    {
      "next month": "YYYYMM",
      "actual sales level in the next month": int,
      "previous prediction": {
        "next month": "YYYYMM",
        "sales level in the next month": int
      },
      "relative error": int,
      "why wrong": str,
      "revision process": str,
      "revised reasoning": {
        "reasoning of the sales in the next month": [...],
        "next month": "YYYYMM",
        "sales level in the next month": int
      }
    }
    """
    pass  # 使用Dict类型，格式由原始模板决定


class GraphState(TypedDict):
    """
    LangGraph 工作流状态
    
    这个状态会在整个图的执行过程中传递和更新。
    每个节点函数接收这个状态，返回需要更新的字段。
    """
    # ===== 输入参数 =====
    shop_name: str                      # 店铺名称（输入）
    shop_id: Optional[str]              # 店铺ID（自动获取）
    input_code: Optional[str]           # 前端选择的数据/Prompt组合码
    
    # ===== 数据检查报告 =====
    data_report: Optional[Dict]         # 数据可用性检查报告
    
    # ===== 数据可用性 =====
    shop_data: Optional[ShopData]       # 店铺数据信息
    satellite_image_base64: Optional[str]  # 卫星图像base64
    
    # ===== 月份迭代控制 =====
    train_months: List[str]             # 训练月份列表
    predict_months: List[str]           # 预测月份列表
    current_month_index: int            # 当前处理的月份索引
    current_phase: Literal["train", "predict"]  # 当前阶段
    
    # ===== 当前月份数据 =====
    current_month_data: Optional[MonthData]  # 当前正在处理的月份数据
    
    # ===== 预测结果 =====
    current_prediction: Optional[PredictionResult]  # 当前预测结果
    
    # ===== 反思记录 =====
    reflections: Dict[str, ReflectionRecord]  # {month: reflection} 反思记录字典
    
    # ===== 最终结果 =====
    train_results: List[Dict]           # 训练阶段所有结果
    predict_results_initial: List[Dict] # 预测阶段初始预测结果
    predict_results_with_reflection: List[Dict]  # 预测阶段反思后预测结果
    
    # ===== 评估指标 =====
    evaluation: Optional[Dict]          # 最终评估指标
    
    # ===== 错误处理 =====
    error: Optional[str]                # 错误信息


def create_initial_state(
    shop_name: str = None,
    shop_id: str = None,
    input_code: str | None = None,
) -> GraphState:
    """创建初始状态"""
    return GraphState(
        shop_name=shop_name or "",
        shop_id=shop_id,
        input_code=input_code,
        data_report=None,
        shop_data=None,
        satellite_image_base64=None,
        train_months=TRAIN_MONTHS.copy(),
        predict_months=PREDICT_MONTHS.copy(),
        current_month_index=0,
        current_phase="train",
        current_month_data=None,
        current_prediction=None,
        reflections={},
        train_results=[],
        predict_results_initial=[],
        predict_results_with_reflection=[],
        evaluation=None,
        error=None,
    )
