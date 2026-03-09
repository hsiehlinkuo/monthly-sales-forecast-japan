# -*- coding: utf-8 -*-
"""
预测节点

职责：
1. predict_initial: 初始预测（不使用反思记录）
2. predict_with_reflection: 反思后预测（使用历史同月份反思记录）
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from state import GraphState, PredictionResult
from utils.prompt_builder import PromptBuilder
from utils.llm_client import LLMClient


def predict_initial(state: GraphState) -> dict:
    """
    初始预测（不使用反思记录）
    
    输入：current_month_data, shop_data, satellite_image_base64
    输出：current_prediction
    """
    month_data = state["current_month_data"]
    if not month_data:
        return {"current_prediction": None}
    
    month = month_data["month"]
    print(f"\n[predict_initial] 执行初始预测: {month}")
    
    try:
        # 使用该月份的Prompt类型
        prompt_type = month_data.get("prompt_type", state["shop_data"]["prompt_type"])
        builder = PromptBuilder(prompt_type)
        
        messages = builder.build_prediction_messages(
            sales_data=month_data["sales_json"],
            trend=month_data["trend"],
            satellite_base64=state.get("satellite_image_base64"),
            promotion_data=month_data.get("promotion_json"),
        )
        
        # 调用LLM
        client = LLMClient()
        result = client.predict(messages, builder.SYSTEM_PROMPT)
        
        # 检查解析是否成功
        if result.get("parse_error"):
            print(f"[predict_initial] LLM响应解析失败")
            # 返回一个标记为失败的预测
            prediction = PredictionResult(
                month=month_data["month"],
                predicted_level=None,
                reasoning=["LLM response parse error"],
                raw_response=result,
            )
            return {"current_prediction": prediction}
        
        # 解析结果
        predicted_level = result.get("sales level in the next month")
        next_month = result.get("next month", month_data["month"])
        reasoning = result.get("reasoning of the sales in the next month", [])
        
        print(f"[predict_initial] 预测结果: {predicted_level}")
        print(f"[predict_initial] 推理: {reasoning[:1] if reasoning else 'N/A'}...")
        
        prediction = PredictionResult(
            month=month_data["month"],  # 数据来源月份
            next_month=str(next_month) if next_month else month_data["month"],  # 预测目标月份
            predicted_level=predicted_level,
            reasoning=reasoning if isinstance(reasoning, list) else [reasoning],
            raw_response=result,
        )
        
        return {"current_prediction": prediction}
        
    except Exception as e:
        print(f"[predict_initial] 错误: {e}")
        return {"error": str(e)}


def predict_with_reflection(state: GraphState) -> dict:
    """
    反思后预测（使用历史同月份反思记录）
    
    输入：current_month_data, reflections, shop_data
    输出：更新predict_results_with_reflection
    """
    month_data = state["current_month_data"]
    if not month_data:
        return {}
    
    month = month_data["month"]
    print(f"\n[predict_with_reflection] 执行反思后预测: {month}")
    
    # 查找同月份的历史反思记录
    # 例如：202502 -> 查找 202402, 202302 等
    month_num = month[4:]  # "02"
    relevant_reflections = []
    
    for ref_month, reflection in state.get("reflections", {}).items():
        if ref_month[4:] == month_num:  # 同月份
            relevant_reflections.append(reflection)
    
    print(f"[predict_with_reflection] 找到 {len(relevant_reflections)} 条同月份反思记录")
    
    if not relevant_reflections:
        print(f"[predict_with_reflection] 无反思记录，使用初始预测结果")
        # 即使没有反思记录，也要记录结果（使用初始预测）
        current_prediction = state.get("current_prediction")
        if current_prediction:
            new_result = {
                "month": month,
                "next_month": current_prediction.get("next_month") if isinstance(current_prediction, dict) else current_prediction.next_month,
                "predicted_level": current_prediction.get("predicted_level") if isinstance(current_prediction, dict) else current_prediction.predicted_level,
                "reasoning": current_prediction.get("reasoning", []) if isinstance(current_prediction, dict) else current_prediction.reasoning,
                "actual_level": month_data.get("actual_level"),
            }
            updated_results = state.get("predict_results_with_reflection", []).copy()
            updated_results.append(new_result)
            return {"predict_results_with_reflection": updated_results}
        return {}
    
    try:
        # 使用该月份的Prompt类型
        prompt_type = month_data.get("prompt_type", state["shop_data"]["prompt_type"])
        builder = PromptBuilder(prompt_type)
        
        messages = builder.build_prediction_with_reflection_messages(
            sales_data=month_data["sales_json"],
            trend=month_data["trend"],
            reflections=relevant_reflections,
            satellite_base64=state.get("satellite_image_base64"),
            promotion_data=month_data.get("promotion_json"),
        )
        
        # 调用LLM
        client = LLMClient()
        result = client.predict(messages, builder.SYSTEM_PROMPT)
        
        predicted_level = result.get("sales level in the next month")
        print(f"[predict_with_reflection] 反思后预测结果: {predicted_level}")
        
        # 添加到结果列表
        new_result = {
            "month": month,
            "next_month": result.get("next month", month),
            "predicted_level": predicted_level,
            "reasoning": result.get("reasoning of the sales in the next month", []),
            "actual_level": month_data.get("actual_level"),
            "raw_response": result,
        }
        
        updated_results = state.get("predict_results_with_reflection", []).copy()
        updated_results.append(new_result)
        
        return {"predict_results_with_reflection": updated_results}
        
    except Exception as e:
        print(f"[predict_with_reflection] 错误: {e}")
        return {"error": str(e)}
