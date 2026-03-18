# -*- coding: utf-8 -*-
"""
预测节点

职责：
1. predict_initial: 初始预测（不使用反思记录）
2. predict_with_reflection: 反思后预测（使用历史同月份反思记录）
"""
from api.logger import log_info, log_warning, log_error

try:
    from state import GraphState, PredictionResult
    from utils.prompt_builder import PromptBuilder
    from utils.llm_client import LLMClient
    from nodes.predict_components import (
        append_prediction_result,
        build_prediction_result_item,
        collect_same_month_reflections,
        extract_prediction_fields,
        normalize_reasoning,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState, PredictionResult
    from task1_monthly_prediction.utils.prompt_builder import PromptBuilder
    from task1_monthly_prediction.utils.llm_client import LLMClient
    from task1_monthly_prediction.nodes.predict_components import (
        append_prediction_result,
        build_prediction_result_item,
        collect_same_month_reflections,
        extract_prediction_fields,
        normalize_reasoning,
    )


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
    log_info(f"[predict_initial] 执行初始预测: {month}")
    
    try:
        # 使用该月份的Prompt类型
        prompt_type = month_data.get("prompt_type", state["shop_data"]["prompt_type"])
        builder = PromptBuilder(prompt_type)
        
        messages = builder.build_prediction_messages(
            shop_id=state.get("shop_id"),
            shop_name=state.get("shop_name"),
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
            log_error("[predict_initial] LLM响应解析失败")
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
        
        log_info(f"[predict_initial] 预测结果: {predicted_level}")
        log_info(f"[predict_initial] 推理: {reasoning[:1] if reasoning else 'N/A'}...")
        
        prediction = PredictionResult(
            month=month_data["month"],  # 数据来源月份
            next_month=str(next_month) if next_month else month_data["month"],  # 预测目标月份
            predicted_level=predicted_level,
            reasoning=normalize_reasoning(reasoning),
            raw_response=result,
        )
        
        return {"current_prediction": prediction}
        
    except Exception as e:
        log_error(f"[predict_initial] 错误: {e}")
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
    log_info(f"[predict_with_reflection] 执行反思后预测: {month}")
    
    # 查找同月份的历史反思记录
    # 例如：202502 -> 查找 202402, 202302 等
    relevant_reflections = collect_same_month_reflections(
        state.get("reflections", {}),
        month,
    )
    
    log_info(f"[predict_with_reflection] 找到 {len(relevant_reflections)} 条同月份反思记录")
    
    if not relevant_reflections:
        log_info(f"[predict_with_reflection] 无反思记录，使用初始预测结果")
        # 即使没有反思记录，也要记录结果（使用初始预测）
        current_prediction = state.get("current_prediction")
        if current_prediction:
            fields = extract_prediction_fields(current_prediction)
            new_result = build_prediction_result_item(
                month=month,
                next_month=fields.get("next_month"),
                predicted_level=fields.get("predicted_level"),
                reasoning=fields.get("reasoning", []),
                actual_level=month_data.get("actual_level"),
            )
            updated_results = append_prediction_result(
                state.get("predict_results_with_reflection", []),
                new_result,
            )
            return {"predict_results_with_reflection": updated_results}
        return {}
    
    try:
        # 使用该月份的Prompt类型
        prompt_type = month_data.get("prompt_type", state["shop_data"]["prompt_type"])
        builder = PromptBuilder(prompt_type)
        
        messages = builder.build_prediction_with_reflection_messages(
            shop_id=state.get("shop_id"),
            shop_name=state.get("shop_name"),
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
        log_info(f"[predict_with_reflection] 反思后预测结果: {predicted_level}")
        
        # 添加到结果列表
        new_result = build_prediction_result_item(
            month=month,
            next_month=result.get("next month", month),
            predicted_level=predicted_level,
            reasoning=result.get("reasoning of the sales in the next month", []),
            actual_level=month_data.get("actual_level"),
            raw_response=result,
        )
        
        updated_results = append_prediction_result(
            state.get("predict_results_with_reflection", []),
            new_result,
        )
        
        return {"predict_results_with_reflection": updated_results}
        
    except Exception as e:
        log_info(f"[predict_with_reflection] 错误: {e}")
        return {"error": str(e)}
