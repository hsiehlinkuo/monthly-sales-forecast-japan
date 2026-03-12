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
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from state import GraphState
from utils.prompt_builder import PromptBuilder
from utils.llm_client import LLMClient
from config import REFLECTIONS_DIR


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
    
    month = month_data["month"]
    next_month = prediction.get("month")
    actual_level = month_data.get("actual_level")
    predicted_level = prediction.get("predicted_level")
    
    print(f"\n[reflect] 反思预测结果: {month} -> {next_month}")
    print(f"[reflect] 预测: {predicted_level}, 真实: {actual_level}")
    
    if actual_level is None:
        print(f"[reflect] 无真实值，跳过反思")
        return {}
    
    # 检查预测值是否有效
    if predicted_level is None:
        print(f"[reflect] 预测值为None（LLM解析失败），标记为错误")
        # 设置一个明显错误的预测值，触发反思
        predicted_level = 0
    
    # 计算误差
    error = predicted_level - actual_level
    is_correct = (error == 0 and predicted_level != 0)
    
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
                prediction=prediction["raw_response"],
                actual_level=actual_level,
            )
        else:
            # 预测错误，生成反思
            messages = builder.build_reflection_messages(
                sales_data=month_data["sales_json"],
                trend=month_data["trend"],
                previous_prediction=prediction["raw_response"],
                actual_level=actual_level,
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
            original_reasoning=prediction.get("reasoning", [])
        )
        
        # 保存到文件
        _save_reflection(state["shop_id"], month, reflection, is_correct)
        
        # 更新状态 - 用输入月份作为key，方便后续按同月份查找
        updated_reflections = state.get("reflections", {}).copy()
        updated_reflections[month] = reflection
        
        # 更新训练结果
        train_result = {
            "month": month,
            "next_month": next_month,
            "predicted_level": predicted_level,
            "actual_level": actual_level,
            "error": error,
            "is_correct": is_correct,
        }
        updated_train_results = state.get("train_results", []).copy()
        updated_train_results.append(train_result)
        
        print(f"[reflect] 反思记录已保存")
        
        return {
            "reflections": updated_reflections,
            "train_results": updated_train_results,
        }
        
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
    if is_correct:
        # 预测正确的情况
        return {
            "next month": str(next_month),
            "actual sales level in the next month": actual_level,
            "previous prediction": {
                "next month": str(next_month),
                "sales level in the next month": predicted_level
            },
            "relative error": 0,
            "why wrong": "accurate estimate",
            "revision process": "accurate estimate",
            "revised reasoning": {
                "reasoning of the sales in the next month": original_reasoning,
                "next month": str(next_month),
                "sales level in the next month": actual_level
            }
        }
    else:
        # 预测错误的情况 - 从LLM结果中提取
        # 处理revision process可能是字符串或列表的情况
        revision_process = llm_result.get("revision process", "")
        if isinstance(revision_process, list):
            revision_process = " ".join(revision_process)
        
        # 获取revised reasoning
        revised_reasoning = llm_result.get("revised reasoning", {})
        if not isinstance(revised_reasoning, dict):
            revised_reasoning = {}
        
        # 确保revised reasoning有正确的结构
        reasoning_list = revised_reasoning.get(
            "reasoning of the sales in the next month",
            revised_reasoning.get("reasoning", [])
        )
        if not isinstance(reasoning_list, list):
            reasoning_list = [str(reasoning_list)] if reasoning_list else []
        
        return {
            "next month": str(next_month),
            "actual sales level in the next month": actual_level,
            "previous prediction": {
                "next month": str(next_month),
                "sales level in the next month": predicted_level
            },
            "relative error": error,
            "why wrong": llm_result.get("why wrong", "unknown"),
            "revision process": revision_process,
            "revised reasoning": {
                "reasoning of the sales in the next month": reasoning_list,
                "next month": str(next_month),
                "sales level in the next month": actual_level
            }
        }


def _save_reflection(shop_id: str, month: str, reflection: dict, is_correct: bool):
    """保存反思记录到文件"""
    REFLECTIONS_DIR.mkdir(parents=True, exist_ok=True)
    
    suffix = "true" if is_correct else "reflection"
    filename = f"{shop_id}_{month}_{suffix}.json"
    filepath = REFLECTIONS_DIR / filename
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(reflection, f, ensure_ascii=False, indent=2)
    
    print(f"[reflect] 保存到: {filepath}")
