# -*- coding: utf-8 -*-
"""
反思节点

职责：
1. 对比预测结果与真实值
2. 预测错误时生成反思记录
3. 预测正确时记录成功案例
4. 保存反思记录供后续预测使用

反思记录格式严格按照原始要求：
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
import json
try:
    from state import GraphState
    from utils.prompt_builder import PromptBuilder
    from utils.llm_client import LLMClient
    from utils.run_governance import emit_active_event
    from config import REFLECTIONS_DIR
    from nodes.reflect_components import (
        build_reflect_state_update,
        build_reflection_record as build_reflection_record_component,
        build_train_result,
        calculate_error_and_correctness,
        extract_prediction_context,
        normalize_predicted_level,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState
    from task1_monthly_prediction.utils.prompt_builder import PromptBuilder
    from task1_monthly_prediction.utils.llm_client import LLMClient
    from task1_monthly_prediction.utils.run_governance import emit_active_event
    from task1_monthly_prediction.config import REFLECTIONS_DIR
    from task1_monthly_prediction.nodes.reflect_components import (
        build_reflect_state_update,
        build_reflection_record as build_reflection_record_component,
        build_train_result,
        calculate_error_and_correctness,
        extract_prediction_context,
        normalize_predicted_level,
    )


def reflect_on_prediction(state: GraphState) -> dict:
    """
    反思节点：对比预测与真实值，生成反思记录
    
    输入：current_prediction, current_month_data
    输出：reflections（更新）, train_results（更新）
    """
    prediction = state.get("current_prediction")
    month_data = state.get("current_month_data")
    
    if not prediction or not month_data:
        return {}
    
    prediction_ctx = extract_prediction_context(prediction)
    month = month_data["month"]
    next_month = prediction_ctx.get("next_month")
    actual_level = month_data.get("actual_level")
    predicted_level = prediction_ctx.get("predicted_level")
    
    print(f"\n[reflect] 反思预测结果: {month} -> {next_month}")
    print(f"[reflect] 预测: {predicted_level}, 真实: {actual_level}")
    
    if actual_level is None:
        print(f"[reflect] 无真实值，跳过反思")
        return {}
    
    # 检查预测值是否有效
    if predicted_level is None:
        print(f"[reflect] 预测值为None（LLM解析失败），标记为错误")
        predicted_level = normalize_predicted_level(predicted_level)
    
    # 计算误差
    error, is_correct = calculate_error_and_correctness(predicted_level, actual_level)
    
    print(f"[reflect] 误差: {error}, 正确: {is_correct}")
    
    try:
        # 使用该月份的Prompt类型
        prompt_type = month_data.get("prompt_type", state["shop_data"]["prompt_type"])
        builder = PromptBuilder(prompt_type)
        client = LLMClient()
        
        if is_correct:
            # 预测正确，记录成功案例
            messages = builder.build_reflection_true_messages(
                sales_data=month_data["sales_json"],
                trend=month_data["trend"],
                prediction=prediction_ctx.get("raw_response", {}),
                actual_level=actual_level,
            )
        else:
            # 预测错误，生成反思
            messages = builder.build_reflection_messages(
                sales_data=month_data["sales_json"],
                trend=month_data["trend"],
                previous_prediction=prediction_ctx.get("raw_response", {}),
                actual_level=actual_level,
            )

        emit_active_event(
            "task1_reflect_payload_prepared",
            month=month,
            next_month=next_month,
            prompt_type=prompt_type,
            predicted_level=predicted_level,
            actual_level=actual_level,
            error=error,
            is_correct=is_correct,
            has_raw_response=bool(prediction_ctx.get("raw_response")),
            reasoning_len=len(prediction_ctx.get("reasoning", [])),
        )
        
        # 调用LLM生成反思
        result = client.predict(messages, builder.SYSTEM_PROMPT)
        
        # 构建符合原始格式的反思记录
        reflection = _build_reflection_record(
            next_month=next_month,
            actual_level=actual_level,
            predicted_level=predicted_level,
            error=error,
            is_correct=is_correct,
            llm_result=result,
            original_reasoning=prediction_ctx.get("reasoning", [])
        )
        
        # 保存到文件
        _save_reflection(state["shop_id"], month, reflection, is_correct)
        emit_active_event(
            "task1_reflect_saved",
            month=month,
            next_month=next_month,
            is_correct=is_correct,
        )
        
        train_result = build_train_result(
            month=month,
            next_month=next_month,
            predicted_level=predicted_level,
            actual_level=actual_level,
            error=error,
            is_correct=is_correct,
        )
        
        print(f"[reflect] 反思记录已保存")
        
        return build_reflect_state_update(
            current_reflections=state.get("reflections", {}),
            month=month,
            reflection=reflection,
            current_train_results=state.get("train_results", []),
            train_result=train_result,
        )
        
    except Exception as e:
        print(f"[reflect] 错误: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}


def _build_reflection_record(
    next_month: str,
    actual_level: int,
    predicted_level: int,
    error: int,
    is_correct: bool,
    llm_result: dict,
    original_reasoning: list
) -> dict:
    """
    构建符合原始格式的反思记录
    
    严格按照 reflection_sample.json 的格式
    """
    return build_reflection_record_component(
        next_month=next_month,
        actual_level=actual_level,
        predicted_level=predicted_level,
        error=error,
        is_correct=is_correct,
        llm_result=llm_result,
        original_reasoning=original_reasoning,
    )


def _save_reflection(shop_id: str, month: str, reflection: dict, is_correct: bool):
    """保存反思记录到文件"""
    REFLECTIONS_DIR.mkdir(parents=True, exist_ok=True)
    
    suffix = "true" if is_correct else "reflection"
    filename = f"{shop_id}_{month}_{suffix}.json"
    filepath = REFLECTIONS_DIR / filename
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(reflection, f, ensure_ascii=False, indent=2)
    
    print(f"[reflect] 保存到: {filepath}")
