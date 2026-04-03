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
import argparse
import sys

try:
    from run_runtime import generate_annual_report, get_shop_name, run_prediction
    from config import PREDICT_MONTHS, TRAIN_MONTHS
    from run_components import resolve_month_ranges
except ModuleNotFoundError:
    from task1_monthly_prediction.run_runtime import (
        generate_annual_report,
        get_shop_name,
        run_prediction,
    )
    from task1_monthly_prediction.config import PREDICT_MONTHS, TRAIN_MONTHS
    from task1_monthly_prediction.run_components import resolve_month_ranges


def create_parser() -> argparse.ArgumentParser:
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
    parser.add_argument("--input-code", type=str, default=None,
                        help="前端选择的数据/Prompt组合码（11/12/22/32/42/52）")
    parser.add_argument("--sequential", action="store_true",
                        help="使用串行LangGraph流程（默认使用并行执行器）")
    parser.add_argument("--workers", type=int, default=4,
                        help="并行执行最大线程数（默认: 4）")
    parser.add_argument("--resume-run-id", type=str, default=None,
                        help="从历史run_id断点续跑（仅并行模式生效）")
    return parser


def parse_cli_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = create_parser()
    return parser.parse_args(argv)


def main(argv: list[str] | None = None):
    args = parse_cli_args(argv)

    shop_name = args.shop
    shop_id = args.shop_id
    train_months, predict_months = resolve_month_ranges(
        args.train_months,
        args.predict_months,
        TRAIN_MONTHS,
        PREDICT_MONTHS,
    )
    
    # 执行预测（数据检查节点会自动解析shop_name/shop_id）
    evaluation = run_prediction(
        shop_name=shop_name,
        shop_id=shop_id,
        train_months=train_months,
        predict_months=predict_months,
        skip_train=args.skip_train,
        input_code=args.input_code,
        use_parallel=not args.sequential,
        workers=args.workers,
        resume_run_id=args.resume_run_id,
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
