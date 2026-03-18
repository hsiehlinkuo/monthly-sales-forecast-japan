# -*- coding: utf-8 -*-
"""
评估节点

职责：
1. 计算QWK（Quadratic Weighted Kappa）
2. 计算MAE、MAPE、wMAPE
3. 生成最终报告
"""
import json
from typing import List, Dict

try:
    from state import GraphState
    from config import PREDICTIONS_DIR, LEVEL_TO_SALES
    from nodes.evaluate_components import (
        add_real_sales_amounts_with_lookup,
        add_sales_conversion as add_sales_conversion_component,
        build_evaluation_payload,
        calculate_level_metrics,
        calculate_sales_metrics_with_lookup,
        quadratic_weighted_kappa,
    )
except ModuleNotFoundError:
    from task1_monthly_prediction.state import GraphState
    from task1_monthly_prediction.config import PREDICTIONS_DIR, LEVEL_TO_SALES
    from task1_monthly_prediction.nodes.evaluate_components import (
        add_real_sales_amounts_with_lookup,
        add_sales_conversion as add_sales_conversion_component,
        build_evaluation_payload,
        calculate_level_metrics,
        calculate_sales_metrics_with_lookup,
        quadratic_weighted_kappa,
    )


def _get_data_loader_cls():
    try:
        from utils.data_loader import DataLoader
    except ModuleNotFoundError:
        from task1_monthly_prediction.utils.data_loader import DataLoader
    return DataLoader


def evaluate_results(state: GraphState) -> dict:
    """
    评估节点：计算各项指标，生成报告
    
    输入：train_results, predict_results_initial, predict_results_with_reflection
    输出：evaluation
    """
    print(f"\n{'='*50}")
    print(f"[evaluate] 开始评估")
    print(f"{'='*50}")
    
    shop_id = state["shop_id"]
    shop_name = state["shop_name"]
    
    # 收集训练阶段结果
    train_results = state.get("train_results", [])
    
    # 收集预测阶段结果
    predict_initial = state.get("predict_results_initial", [])
    predict_with_ref = state.get("predict_results_with_reflection", [])
    
    # 为预测结果添加真实销售额
    predict_with_sales = _add_real_sales_amounts(predict_with_ref, shop_name, shop_id)
    
    # 计算训练阶段指标（基于等级）
    train_metrics_level = _calculate_metrics(train_results) if train_results else {}
    
    # 计算预测阶段指标（基于等级）
    initial_metrics_level = _calculate_metrics(predict_initial) if predict_initial else {}
    reflection_metrics_level = _calculate_metrics(predict_with_ref) if predict_with_ref else {}
    
    # 计算预测阶段指标（基于真实销售额）
    initial_metrics_sales = _calculate_sales_metrics(predict_initial, shop_name, shop_id) if predict_initial else {}
    reflection_metrics_sales = _calculate_sales_metrics(predict_with_ref, shop_name, shop_id) if predict_with_ref else {}
    
    evaluation = build_evaluation_payload(
        shop_id=shop_id,
        shop_name=shop_name,
        train_results=train_results,
        predict_initial=predict_initial,
        predict_with_reflection=predict_with_ref,
        predict_with_sales=predict_with_sales,
        train_metrics_level=train_metrics_level,
        initial_metrics_level=initial_metrics_level,
        reflection_metrics_level=reflection_metrics_level,
        initial_metrics_sales=initial_metrics_sales,
        reflection_metrics_sales=reflection_metrics_sales,
    )
    
    # 打印报告
    _print_report(evaluation)
    
    # 保存报告
    _save_report(shop_id, evaluation)
    
    return {"evaluation": evaluation}


def _add_real_sales_amounts(results: List[Dict], shop_name: str, shop_id: str) -> List[Dict]:
    """为预测结果添加真实销售额（从Excel文件读取）"""
    DataLoader = _get_data_loader_cls()
    
    try:
        loader = DataLoader(shop_name)
        return add_real_sales_amounts_with_lookup(
            results,
            get_real_sales_amount_fn=loader.get_real_sales_amount,
            level_to_sales=LEVEL_TO_SALES,
        )
        
    except Exception as e:
        print(f"[_add_real_sales_amounts] 错误: {e}")
        # 如果出错，回退到原来的方法
        return _add_sales_conversion(results)


def _add_sales_conversion(results: List[Dict]) -> List[Dict]:
    """为预测结果添加销售额转换"""
    return add_sales_conversion_component(results, level_to_sales=LEVEL_TO_SALES)


def _calculate_metrics(results: List[Dict]) -> Dict:
    """计算评估指标（基于等级）"""
    return calculate_level_metrics(results)


def _calculate_sales_metrics(results: List[Dict], shop_name: str, shop_id: str) -> Dict:
    """计算评估指标（基于真实销售额）"""
    DataLoader = _get_data_loader_cls()
    
    if not results:
        return {}
    
    try:
        loader = DataLoader(shop_name)
        return calculate_sales_metrics_with_lookup(
            results,
            get_real_sales_amount_fn=loader.get_real_sales_amount,
            level_to_sales=LEVEL_TO_SALES,
        )
        
    except Exception as e:
        print(f"[_calculate_sales_metrics] 错误: {e}")
        # 如果出错，回退到基于等级的计算
        return _calculate_metrics(results)


def _quadratic_weighted_kappa(y_true, y_pred, min_rating, max_rating):
    """计算Quadratic Weighted Kappa"""
    return quadratic_weighted_kappa(y_true, y_pred, min_rating, max_rating)


def _print_report(evaluation: Dict):
    """打印评估报告"""
    print(f"\n{'='*60}")
    print(f"评估报告")
    print(f"{'='*60}")
    print(f"店铺ID: {evaluation['shop_id']}")
    print(f"店铺名: {evaluation['shop_name']}")
    
    print(f"\n--- 训练阶段 ---")
    train = evaluation.get("train_metrics", {})
    if train:
        print(f"样本数: {train.get('count', 0)}")
        print(f"QWK: {train.get('qwk', 'N/A')}")
        print(f"准确率: {train.get('accuracy', 'N/A')}")
        print(f"MAE: {train.get('mae', 'N/A')}")
        print(f"MAPE: {train.get('mape', 'N/A')}%")
        print(f"wMAPE: {train.get('wmape', 'N/A')}%")
    
    # 获取预测总数
    predict_total = len(evaluation.get("predict_results_with_reflection", []))
    
    print(f"\n--- 预测阶段（初始）---")
    initial = evaluation.get("predict_initial_metrics", {})
    if initial:
        print(f"预测月份: {predict_total}, 有真实值: {initial.get('count', 0)}")
        print(f"QWK: {initial.get('qwk', 'N/A')}")
        print(f"准确率: {initial.get('accuracy', 'N/A')}")
        print(f"MAE: {initial.get('mae', 'N/A')}")
        print(f"MAPE: {initial.get('mape', 'N/A')}%")
        print(f"wMAPE: {initial.get('wmape', 'N/A')}%")
    
    print(f"\n--- 预测阶段（反思后）---")
    reflection = evaluation.get("predict_reflection_metrics", {})
    if reflection:
        print(f"预测月份: {predict_total}, 有真实值: {reflection.get('count', 0)}")
        print(f"QWK: {reflection.get('qwk', 'N/A')}")
        print(f"准确率: {reflection.get('accuracy', 'N/A')}")
        print(f"MAE: {reflection.get('mae', 'N/A')}")
        print(f"MAPE: {reflection.get('mape', 'N/A')}%")
        print(f"wMAPE: {reflection.get('wmape', 'N/A')}%")
    
    print(f"\n{'='*60}")


def _save_report(shop_id: str, evaluation: Dict):
    """保存评估报告"""
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    
    filepath = PREDICTIONS_DIR / f"{shop_id}_evaluation.json"
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(evaluation, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"[evaluate] 报告已保存: {filepath}")
