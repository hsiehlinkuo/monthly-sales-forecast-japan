#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
销售预测工作流入口

使用方法：
    # 简化模式：只输入店铺，自动执行完整训练+预测
    python run.py --shop "山陽下市店"
    python run.py --shop-id 330155
    
    # 自定义模式：指定训练和预测月份
    python run.py --shop "山陽下市店" --train-months 202204 202205 --predict-months 202404
    
    # 跳过训练（使用已有反思记录）
    python run.py --shop "山陽下市店" --skip-train
"""
import json
import argparse
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from state import create_initial_state
from graph import create_app
from utils.data_loader import DataLoader
from config import TRAIN_MONTHS, PREDICT_MONTHS, PREDICTIONS_DIR, LEVEL_TO_SALES


def get_shop_name(shop_id: str) -> str:
    """从shop_id反查店铺名"""
    import pandas as pd
    from config import TRAFFIC_CSV
    df = pd.read_csv(TRAFFIC_CSV)
    row = df[df["store_CD"] == int(shop_id)]
    if row.empty:
        raise ValueError(f"找不到店铺ID {shop_id}")
    return row["store_name"].iloc[0]


def run_prediction(shop_name: str = None, shop_id: str = None, train_months: list = None, predict_months: list = None, skip_train: bool = False) -> dict:
    """
    执行预测工作流
    
    Args:
        shop_name: 店铺名称（与shop_id二选一）
        shop_id: 店铺ID（与shop_name二选一）
        train_months: 训练月份列表
        predict_months: 预测月份列表
        skip_train: 是否跳过训练
    
    Returns:
        评估结果字典
    """
    # 确保有店铺标识
    if not shop_name and not shop_id:
        raise ValueError("必须提供 shop_name 或 shop_id")
    
    display_name = shop_name or f"ID:{shop_id}"
    
    print(f"\n{'='*60}")
    print(f"HokkaHokkaTei 销售预测工作流")
    print(f"{'='*60}")
    print(f"店铺: {display_name}")
    if train_months:
        print(f"训练月份: {len(train_months)}个 ({train_months[0]} - {train_months[-1]})")
    else:
        print(f"训练月份: 跳过训练" if skip_train else f"训练月份: 使用默认")
    if predict_months:
        print(f"预测月份: {len(predict_months)}个 ({predict_months[0]} - {predict_months[-1]})")
    print(f"{'='*60}\n")
    
    # 创建初始状态（支持shop_name或shop_id）
    initial_state = create_initial_state(shop_name=shop_name, shop_id=shop_id)
    
    # 更新月份配置
    if skip_train:
        initial_state["train_months"] = []
    elif train_months:
        initial_state["train_months"] = train_months
    
    if predict_months:
        initial_state["predict_months"] = predict_months
    
    # 创建并运行工作流
    app = create_app()
    
    print("开始执行工作流...\n")
    
    # 执行图（增加递归限制以支持完整流程）
    final_state = app.invoke(
        initial_state,
        config={"recursion_limit": 300}
    )
    
    # 检查错误
    if final_state.get("error"):
        print(f"\n错误: {final_state['error']}")
        return None
    
    print("\n工作流执行完成！")
    
    return final_state.get("evaluation")


def generate_annual_report(evaluation: dict, shop_name: str, shop_id: str) -> str:
    """
    生成全年预测报告
    
    Args:
        evaluation: 评估结果
        shop_name: 店铺名称
        shop_id: 店铺ID
    
    Returns:
        报告文件路径
    """
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    
    report = {
        "report_time": datetime.now().isoformat(),
        "shop_id": shop_id,
        "shop_name": shop_name,
        "summary": {
            "train_samples": evaluation.get("train_metrics", {}).get("count", 0),
            "predict_samples": evaluation.get("predict_reflection_metrics", {}).get("count", 0),
            "train_qwk": evaluation.get("train_metrics", {}).get("qwk"),
            "train_accuracy": evaluation.get("train_metrics", {}).get("accuracy"),
            "predict_initial_qwk": evaluation.get("predict_initial_metrics", {}).get("qwk"),
            "predict_reflection_qwk": evaluation.get("predict_reflection_metrics", {}).get("qwk"),
        },
        "train_results": evaluation.get("train_results", []),
        "predict_results": {
            "initial": evaluation.get("predict_results_initial", []),
            "with_reflection": evaluation.get("predict_results_with_reflection", []),
        },
        "metrics": {
            "train": evaluation.get("train_metrics", {}),
            "predict_initial": evaluation.get("predict_initial_metrics", {}),
            "predict_with_reflection": evaluation.get("predict_reflection_metrics", {}),
        }
    }
    
    # 保存报告
    report_path = PREDICTIONS_DIR / f"{shop_id}_annual_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    
    # 打印摘要
    print(f"\n{'='*60}")
    print(f"全年预测报告")
    print(f"{'='*60}")
    print(f"店铺: {shop_name} ({shop_id})")
    print(f"生成时间: {report['report_time']}")
    
    # 训练阶段
    train_metrics = evaluation.get("train_metrics", {})
    print(f"\n--- 训练阶段 ({report['summary']['train_samples']}个月) ---")
    if train_metrics:
        print(f"QWK: {train_metrics.get('qwk', 'N/A')}")
        print(f"准确率: {train_metrics.get('accuracy', 0):.2%}")
        print(f"MAE: {train_metrics.get('mae', 'N/A')}")
        print(f"MAPE: {train_metrics.get('mape', 'N/A')}%")
        print(f"wMAPE: {train_metrics.get('wmape', 'N/A')}%")
    
    # 预测阶段
    initial_metrics = evaluation.get("predict_initial_metrics", {})
    reflection_metrics = evaluation.get("predict_reflection_metrics", {})
    
    # 获取预测结果总数（包括没有真实值的）
    predict_total = len(evaluation.get("predict_results_with_reflection", []))
    predict_with_actual = reflection_metrics.get("count", 0)
    
    print(f"\n--- 预测阶段 ({predict_total}个月, {predict_with_actual}个月有真实值) ---")
    print(f"{'指标':<12} {'初始预测':<12} {'反思后预测':<12}")
    print("-" * 36)
    print(f"{'QWK':<12} {str(initial_metrics.get('qwk', 'N/A')):<12} {str(reflection_metrics.get('qwk', 'N/A')):<12}")
    print(f"{'准确率':<12} {str(initial_metrics.get('accuracy', 'N/A')):<12} {str(reflection_metrics.get('accuracy', 'N/A')):<12}")
    print(f"{'MAE':<12} {str(initial_metrics.get('mae', 'N/A')):<12} {str(reflection_metrics.get('mae', 'N/A')):<12}")
    print(f"{'MAPE%':<12} {str(initial_metrics.get('mape', 'N/A')):<12} {str(reflection_metrics.get('mape', 'N/A')):<12}")
    print(f"{'wMAPE%':<12} {str(initial_metrics.get('wmape', 'N/A')):<12} {str(reflection_metrics.get('wmape', 'N/A')):<12}")
    
    # 打印逐月预测结果
    print(f"\n--- 逐月预测详情 ---")
    print(f"{'预测月份':<8} {'初始预测':<8} {'反思预测':<8} {'真实值':<8} {'预测销售额':<12} {'真实销售额':<12}")
    print("-" * 68)
    
    initial_results = {r["month"]: r for r in report["predict_results"]["initial"]}
    reflection_results = {r["month"]: r for r in report["predict_results"]["with_reflection"]}
    sales_results = {r["month"]: r for r in evaluation.get("predict_results_with_sales", [])}
    
    all_months = sorted(set(initial_results.keys()) | set(reflection_results.keys()))
    for month in all_months:
        init = initial_results.get(month, {})
        refl = reflection_results.get(month, {})
        sales = sales_results.get(month, {})
        
        # 使用next_month作为显示的预测月份
        next_month = refl.get("next_month") or init.get("next_month", month)
        actual = init.get("actual_level") or refl.get("actual_level")
        init_pred = init.get("predicted_level", "-")
        refl_pred = refl.get("predicted_level")
        
        # 使用真实销售额
        pred_sales = LEVEL_TO_SALES.get(refl_pred, 0) if refl_pred else 0
        real_sales = sales.get("actual_sales")  # 从Excel读取的真实销售额
        
        pred_sales_str = f"{pred_sales:,}" if pred_sales else "-"
        real_sales_str = f"{real_sales:,}" if real_sales else "-"
        
        print(f"{next_month:<8} {str(init_pred):<8} {str(refl_pred) if refl_pred else '-':<8} {str(actual) if actual else '-':<8} {pred_sales_str:<12} {real_sales_str:<12}")
    
    print(f"\n报告已保存: {report_path}")
    print(f"{'='*60}")
    
    return str(report_path)


def main():
    parser = argparse.ArgumentParser(
        description="HokkaHokkaTei 销售预测工作流",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 完整流程（训练24个月 + 预测11个月）
  python run.py --shop "山陽下市店"
  
  # 使用店铺ID
  python run.py --shop-id 330155
  
  # 自定义月份范围
  python run.py --shop "山陽下市店" --train-months 202204 202205 --predict-months 202404
  
  # 跳过训练（使用已有反思记录）
  python run.py --shop "山陽下市店" --skip-train
        """
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--shop", type=str, help="店铺名称")
    group.add_argument("--shop-id", type=str, help="店铺ID")
    
    parser.add_argument("--train-months", type=str, nargs="+", 
                        default=None, help="训练月份列表（默认: 202204-202403）")
    parser.add_argument("--predict-months", type=str, nargs="+",
                        default=None, help="预测月份列表（默认: 202404-202502）")
    parser.add_argument("--skip-train", action="store_true",
                        help="跳过训练阶段，直接预测（使用已有反思记录）")
    
    args = parser.parse_args()
    
    # 获取店铺信息
    shop_name = args.shop
    shop_id = args.shop_id
    
    # 确定月份范围
    train_months = args.train_months if args.train_months else TRAIN_MONTHS
    predict_months = args.predict_months if args.predict_months else PREDICT_MONTHS
    
    # 执行预测（数据检查节点会自动解析shop_name/shop_id）
    evaluation = run_prediction(
        shop_name=shop_name,
        shop_id=shop_id,
        train_months=train_months,
        predict_months=predict_months,
        skip_train=args.skip_train
    )
    
    if evaluation:
        # 从evaluation中获取shop_id和shop_name
        final_shop_id = evaluation.get("shop_id", shop_id)
        final_shop_name = evaluation.get("shop_name", shop_name or "Unknown")
        
        # 生成全年报告
        generate_annual_report(evaluation, final_shop_name, final_shop_id)
    else:
        print("预测失败，无法生成报告")
        sys.exit(1)


if __name__ == "__main__":
    main()
