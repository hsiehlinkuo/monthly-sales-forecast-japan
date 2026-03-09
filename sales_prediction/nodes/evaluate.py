# -*- coding: utf-8 -*-
"""
评估节点

职责：
1. 计算QWK（Quadratic Weighted Kappa）
2. 计算MAE、MAPE、wMAPE
3. 生成最终报告
"""
import json
import sys
from pathlib import Path
from typing import List, Dict
import numpy as np

sys.path.append(str(Path(__file__).parent.parent))

from state import GraphState
from config import PREDICTIONS_DIR, LEVEL_TO_SALES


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
    
    evaluation = {
        "shop_id": shop_id,
        "shop_name": shop_name,
        "train_metrics": train_metrics_level,  # 训练阶段保持基于等级
        "predict_initial_metrics": initial_metrics_sales,  # 预测阶段使用基于销售额
        "predict_reflection_metrics": reflection_metrics_sales,  # 预测阶段使用基于销售额
        "predict_initial_metrics_level": initial_metrics_level,  # 保留等级指标供参考
        "predict_reflection_metrics_level": reflection_metrics_level,  # 保留等级指标供参考
        "train_results": train_results,
        "predict_results_initial": predict_initial,
        "predict_results_with_reflection": predict_with_ref,
        "predict_results_with_sales": predict_with_sales,  # 带真实销售额的结果
    }
    
    # 打印报告
    _print_report(evaluation)
    
    # 保存报告
    _save_report(shop_id, evaluation)
    
    return {"evaluation": evaluation}


def _add_real_sales_amounts(results: List[Dict], shop_name: str, shop_id: str) -> List[Dict]:
    """为预测结果添加真实销售额（从Excel文件读取）"""
    from utils.data_loader import DataLoader
    
    try:
        loader = DataLoader(shop_name)
        converted = []
        
        for r in results:
            next_month = r.get("next_month", "")
            predicted_level = r.get("predicted_level")
            actual_level = r.get("actual_level")
            
            # 获取真实销售额
            real_sales = loader.get_real_sales_amount(next_month) if next_month else None
            
            item = {
                "month": r.get("month"),
                "next_month": next_month,
                "predicted_level": predicted_level,
                "actual_level": actual_level,
                "predicted_sales": LEVEL_TO_SALES.get(predicted_level, 0) if predicted_level else 0,
                "actual_sales": real_sales,  # 真实销售额
                "actual_sales_from_level": LEVEL_TO_SALES.get(actual_level, 0) if actual_level else None,  # 等级转换的销售额
            }
            converted.append(item)
        
        return converted
        
    except Exception as e:
        print(f"[_add_real_sales_amounts] 错误: {e}")
        # 如果出错，回退到原来的方法
        return _add_sales_conversion(results)


def _add_sales_conversion(results: List[Dict]) -> List[Dict]:
    """为预测结果添加销售额转换"""
    converted = []
    for r in results:
        item = {
            "month": r.get("month"),
            "next_month": r.get("next_month", ""),
            "predicted_level": r.get("predicted_level"),
            "actual_level": r.get("actual_level"),
            "predicted_sales": LEVEL_TO_SALES.get(r.get("predicted_level"), 0),
            "actual_sales": LEVEL_TO_SALES.get(r.get("actual_level"), 0) if r.get("actual_level") else None,
        }
        converted.append(item)
    return converted


def _calculate_metrics(results: List[Dict]) -> Dict:
    """计算评估指标（基于等级）"""
    if not results:
        return {}
    
    # 提取预测值和真实值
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
    
    predictions = np.array(predictions)
    actuals = np.array(actuals)
    
    # 计算等级指标
    qwk = _quadratic_weighted_kappa(actuals, predictions, 1, 20)
    accuracy = np.mean(predictions == actuals)
    
    # 基于等级计算误差指标
    mae = np.mean(np.abs(predictions - actuals))
    mape = np.mean(np.abs((predictions - actuals) / actuals)) * 100
    wmape = np.sum(np.abs(predictions - actuals)) / np.sum(actuals) * 100
    
    return {
        "count": len(predictions),
        "qwk": round(qwk, 4),
        "accuracy": round(accuracy, 4),
        "mae": round(mae, 4),
        "mape": round(mape, 2),
        "wmape": round(wmape, 2),
    }


def _calculate_sales_metrics(results: List[Dict], shop_name: str, shop_id: str) -> Dict:
    """计算评估指标（基于真实销售额）"""
    from utils.data_loader import DataLoader
    
    if not results:
        return {}
    
    try:
        loader = DataLoader(shop_name)
        
        # 提取预测销售额和真实销售额
        predicted_sales_list = []
        actual_sales_list = []
        predicted_levels = []
        actual_levels = []
        
        for r in results:
            pred_level = r.get("predicted_level")
            actual_level = r.get("actual_level")
            next_month = r.get("next_month", "")
            
            if pred_level is not None and actual_level is not None and next_month:
                # 预测销售额：从等级转换
                pred_sales = LEVEL_TO_SALES.get(pred_level, 0)
                
                # 真实销售额：从Excel读取
                real_sales = loader.get_real_sales_amount(next_month)
                
                if pred_sales and real_sales:
                    predicted_sales_list.append(pred_sales)
                    actual_sales_list.append(real_sales)
                    predicted_levels.append(pred_level)
                    actual_levels.append(actual_level)
        
        if not predicted_sales_list:
            return {}
        
        predicted_sales = np.array(predicted_sales_list)
        actual_sales = np.array(actual_sales_list)
        predicted_levels = np.array(predicted_levels)
        actual_levels = np.array(actual_levels)
        
        # 计算等级指标（QWK和准确率仍基于等级）
        qwk = _quadratic_weighted_kappa(actual_levels, predicted_levels, 1, 20)
        accuracy = np.mean(predicted_levels == actual_levels)
        
        # 基于真实销售额计算误差指标
        mae = np.mean(np.abs(predicted_sales - actual_sales))
        mape = np.mean(np.abs((predicted_sales - actual_sales) / actual_sales)) * 100
        wmape = np.sum(np.abs(predicted_sales - actual_sales)) / np.sum(actual_sales) * 100
        
        return {
            "count": len(predicted_sales),
            "qwk": round(qwk, 4),
            "accuracy": round(accuracy, 4),
            "mae": round(mae, 2),  # 销售额MAE，保留2位小数
            "mape": round(mape, 2),
            "wmape": round(wmape, 2),
        }
        
    except Exception as e:
        print(f"[_calculate_sales_metrics] 错误: {e}")
        # 如果出错，回退到基于等级的计算
        return _calculate_metrics(results)


def _quadratic_weighted_kappa(y_true, y_pred, min_rating, max_rating):
    """计算Quadratic Weighted Kappa"""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    
    num_ratings = max_rating - min_rating + 1
    
    # 构建混淆矩阵
    conf_mat = np.zeros((num_ratings, num_ratings))
    for t, p in zip(y_true, y_pred):
        conf_mat[int(t) - min_rating, int(p) - min_rating] += 1
    
    # 构建权重矩阵
    weights = np.zeros((num_ratings, num_ratings))
    for i in range(num_ratings):
        for j in range(num_ratings):
            weights[i, j] = ((i - j) ** 2) / ((num_ratings - 1) ** 2)
    
    # 计算期望矩阵
    hist_true = np.sum(conf_mat, axis=1)
    hist_pred = np.sum(conf_mat, axis=0)
    expected = np.outer(hist_true, hist_pred) / np.sum(conf_mat)
    
    # 计算QWK
    num = np.sum(weights * conf_mat)
    den = np.sum(weights * expected)
    
    if den == 0:
        return 1.0
    
    return 1 - (num / den)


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
