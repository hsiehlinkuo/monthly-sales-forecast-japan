#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
run.py 运行时逻辑

将 CLI 解析与执行流程分离，便于测试与复用。
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Dict, Optional

import pandas as pd

try:
    from state import create_initial_state
    from graph import create_app
    from parallel_training import run_parallel_prediction_workflow
    from config import (
        LEVEL_TO_SALES,
        PREDICTIONS_DIR,
        TRAFFIC_CSV,
    )
    from run_components import build_monthly_display_rows, build_report_payload
except ModuleNotFoundError:
    from task1_monthly_prediction.state import create_initial_state
    from task1_monthly_prediction.graph import create_app
    from task1_monthly_prediction.parallel_training import run_parallel_prediction_workflow
    from task1_monthly_prediction.config import (
        LEVEL_TO_SALES,
        PREDICTIONS_DIR,
        TRAFFIC_CSV,
    )
    from task1_monthly_prediction.run_components import (
        build_monthly_display_rows,
        build_report_payload,
    )


def get_shop_name(shop_id: str) -> str:
    """从shop_id反查店铺名"""
    df = pd.read_csv(TRAFFIC_CSV)
    row = df[df["store_CD"] == int(shop_id)]
    if row.empty:
        raise ValueError(f"找不到店铺ID {shop_id}")
    return row["store_name"].iloc[0]


def _print_workflow_header(
    display_name: str,
    train_months,
    predict_months,
    skip_train: bool,
) -> None:
    print(f"\n{'=' * 60}")
    print("HokkaHokkaTei 销售预测工作流")
    print(f"{'=' * 60}")
    print(f"店铺: {display_name}")
    if train_months:
        print(f"训练月份: {len(train_months)}个 ({train_months[0]} - {train_months[-1]})")
    else:
        print("训练月份: 跳过训练" if skip_train else "训练月份: 使用默认")
    if predict_months:
        print(f"预测月份: {len(predict_months)}个 ({predict_months[0]} - {predict_months[-1]})")
    print(f"{'=' * 60}\n")
    print("开始执行工作流...\n")


def run_prediction(
    shop_name: str = None,
    shop_id: str = None,
    train_months: list = None,
    predict_months: list = None,
    skip_train: bool = False,
    input_code: str = None,
    use_parallel: bool = True,
    workers: int = 4,
    resume_run_id: str = None,
) -> Optional[Dict]:
    """
    执行预测工作流。
    """
    if not shop_name and not shop_id:
        raise ValueError("必须提供 shop_name 或 shop_id")

    display_name = shop_name or f"ID:{shop_id}"
    _print_workflow_header(
        display_name=display_name,
        train_months=train_months,
        predict_months=predict_months,
        skip_train=skip_train,
    )

    if use_parallel:
        final_state = run_parallel_prediction_workflow(
            shop_name=shop_name,
            shop_id=shop_id,
            train_months=train_months,
            predict_months=predict_months,
            skip_train=skip_train,
            input_code=input_code,
            max_workers=workers,
            resume_run_id=resume_run_id,
        )
    else:
        initial_state = create_initial_state(
            shop_name=shop_name,
            shop_id=shop_id,
            input_code=input_code,
        )
        if skip_train:
            initial_state["train_months"] = []
        elif train_months:
            initial_state["train_months"] = train_months

        if predict_months:
            initial_state["predict_months"] = predict_months

        if input_code is not None:
            initial_state["input_code"] = input_code

        app = create_app()
        final_state = app.invoke(initial_state, config={"recursion_limit": 300})

    if final_state.get("error"):
        print(f"\n错误: {final_state['error']}")
        return None

    print("\n工作流执行完成！")
    evaluation = final_state.get("evaluation")
    if evaluation is not None:
        evaluation["run_id"] = final_state.get("run_id")
    return evaluation


def generate_annual_report(evaluation: Dict, shop_name: str, shop_id: str) -> str:
    """
    生成全年预测报告。
    """
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)

    report = build_report_payload(
        evaluation=evaluation,
        shop_name=shop_name,
        shop_id=shop_id,
        report_time=datetime.now().isoformat(),
    )

    report_path = PREDICTIONS_DIR / f"{shop_id}_annual_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n{'=' * 60}")
    print("全年预测报告")
    print(f"{'=' * 60}")
    print(f"店铺: {shop_name} ({shop_id})")
    print(f"生成时间: {report['report_time']}")

    train_metrics = evaluation.get("train_metrics", {})
    print(f"\n--- 训练阶段 ({report['summary']['train_samples']}个月) ---")
    if train_metrics:
        print(f"QWK: {train_metrics.get('qwk', 'N/A')}")
        print(f"准确率: {train_metrics.get('accuracy', 0):.2%}")
        print(f"MAE: {train_metrics.get('mae', 'N/A')}")
        print(f"MAPE: {train_metrics.get('mape', 'N/A')}%")
        print(f"wMAPE: {train_metrics.get('wmape', 'N/A')}%")

    initial_metrics = evaluation.get("predict_initial_metrics", {})
    reflection_metrics = evaluation.get("predict_reflection_metrics", {})
    predict_total = len(evaluation.get("predict_results_with_reflection", []))
    predict_with_actual = reflection_metrics.get("count", 0)

    print(f"\n--- 预测阶段 ({predict_total}个月, {predict_with_actual}个月有真实值) ---")
    print(f"{'指标':<12} {'初始预测':<12} {'反思后预测':<12}")
    print("-" * 36)
    print(
        f"{'QWK':<12} "
        f"{str(initial_metrics.get('qwk', 'N/A')):<12} "
        f"{str(reflection_metrics.get('qwk', 'N/A')):<12}"
    )
    print(
        f"{'准确率':<12} "
        f"{str(initial_metrics.get('accuracy', 'N/A')):<12} "
        f"{str(reflection_metrics.get('accuracy', 'N/A')):<12}"
    )
    print(
        f"{'MAE':<12} "
        f"{str(initial_metrics.get('mae', 'N/A')):<12} "
        f"{str(reflection_metrics.get('mae', 'N/A')):<12}"
    )
    print(
        f"{'MAPE%':<12} "
        f"{str(initial_metrics.get('mape', 'N/A')):<12} "
        f"{str(reflection_metrics.get('mape', 'N/A')):<12}"
    )
    print(
        f"{'wMAPE%':<12} "
        f"{str(initial_metrics.get('wmape', 'N/A')):<12} "
        f"{str(reflection_metrics.get('wmape', 'N/A')):<12}"
    )

    print("\n--- 逐月预测详情 ---")
    print(
        f"{'预测月份':<8} {'初始预测':<8} {'反思预测':<8} {'真实值':<8} "
        f"{'预测销售额':<12} {'真实销售额':<12}"
    )
    print("-" * 68)

    rows = build_monthly_display_rows(
        report=report,
        evaluation=evaluation,
        level_to_sales=LEVEL_TO_SALES,
    )
    for row in rows:
        print(
            f"{row['next_month']:<8} "
            f"{str(row['init_pred']):<8} "
            f"{str(row['refl_pred']) if row['refl_pred'] else '-':<8} "
            f"{str(row['actual']) if row['actual'] else '-':<8} "
            f"{row['pred_sales_str']:<12} "
            f"{row['real_sales_str']:<12}"
        )

    print(f"\n报告已保存: {report_path}")
    print(f"{'=' * 60}")
    return str(report_path)
