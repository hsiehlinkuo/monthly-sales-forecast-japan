import asyncio
import json
import subprocess
from pathlib import Path
from typing import Callable

from api.logger import log_error, log_info, log_warning


TRAIN_MONTHS = [
    "202204",
    "202205",
    "202206",
    "202207",
    "202208",
    "202209",
    "202210",
    "202211",
    "202212",
    "202301",
    "202302",
    "202303",
    "202304",
    "202305",
    "202306",
    "202307",
    "202308",
    "202309",
    "202310",
    "202311",
    "202312",
    "202401",
    "202402",
]


def check_has_reflections(store_id: str, reflections_root: Path) -> bool:
    """
    检查店铺是否已有完整的reflection文件。
    """
    if not reflections_root.exists():
        return False

    missing_months = []
    for month in TRAIN_MONTHS:
        reflection_file = reflections_root / f"{store_id}_{month}_reflection.json"
        true_file = reflections_root / f"{store_id}_{month}_true.json"
        if not reflection_file.exists() and not true_file.exists():
            missing_months.append(month)

    if missing_months:
        print(
            f"店铺 {store_id} 缺少 {len(missing_months)} 个月的训练记录: "
            f"{missing_months[:5]}{'...' if len(missing_months) > 5 else ''}"
        )
        print("  → 需要完整训练")
        return False

    print(f"店铺 {store_id} 有完整的训练记录（{len(TRAIN_MONTHS)}个月），可以跳过训练")
    return True


def generate_prediction_report(
    store_id: str,
    *,
    project_root: Path,
    check_has_reflections_fn: Callable[[str], bool],
    input_code: str | None = None,
    skip_train: bool | None = None,
) -> bool:
    """
    调用预测代码生成报告（subprocess方式，兼容保留）。
    """
    try:
        if skip_train is None:
            has_reflections = check_has_reflections_fn(store_id)
            skip_train = has_reflections
        else:
            has_reflections = bool(skip_train)
        cmd = ["python3", "task1_monthly_prediction/run.py", "--shop-id", store_id]
        if input_code:
            cmd.extend(["--input-code", str(input_code)])

        if skip_train:
            cmd.append("--skip-train")
            log_info(f"店铺 {store_id} 已有reflection文件，跳过训练阶段")
        else:
            log_info(f"店铺 {store_id} 没有reflection文件，执行完整训练")

        log_info(f"执行命令: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            cwd=project_root,
            capture_output=True,
            text=True,
        )

        if result.returncode == 0:
            log_info(f"店铺 {store_id} 预测报告生成成功")
            return True

        log_error(f"店铺 {store_id} 预测报告生成失败:")
        log_error(f"STDOUT: {result.stdout}")
        log_error(f"STDERR: {result.stderr}")
        return False
    except Exception as exc:
        log_error(f"店铺 {store_id} 预测报告生成异常: {exc}")
        return False


async def generate_prediction_report_async(
    store_id: str,
    *,
    task1_available: bool,
    quick_predict_async_fn,
    fallback_generate_fn: Callable[[str], bool],
    check_has_reflections_fn: Callable[[str], bool],
    predictions_root: Path,
    cache_key: str | None = None,
    input_code: str | None = None,
    skip_train: bool | None = None,
) -> bool:
    """
    异步调用预测代码生成报告（优先API适配器）。
    """
    if not task1_available or quick_predict_async_fn is None:
        log_warning("任务1模块不可用，回退到subprocess方式")
        loop = asyncio.get_event_loop()
        def _fallback_call():
            try:
                return fallback_generate_fn(store_id, skip_train=skip_train, input_code=input_code)
            except TypeError:
                # 兼容旧签名：fallback_generate_fn(store_id)
                return fallback_generate_fn(store_id)

        return await loop.run_in_executor(None, _fallback_call)

    try:
        if skip_train is None:
            has_reflections = check_has_reflections_fn(store_id)
            skip_train = has_reflections
        else:
            has_reflections = bool(skip_train)
        log_info(f"开始异步预测: 店铺 {store_id}")
        if skip_train:
            log_info(f"店铺 {store_id} 已有reflection文件，跳过训练阶段")
        else:
            log_info(f"店铺 {store_id} 没有reflection文件，执行完整训练")

        evaluation = await quick_predict_async_fn(
            shop_id=store_id,
            skip_train=skip_train,
            input_code=input_code,
        )
        if not evaluation:
            log_error(f"店铺 {store_id} 预测报告生成失败")
            return False

        log_info(f"店铺 {store_id} 预测报告生成成功")
        predictions_root.mkdir(parents=True, exist_ok=True)
        key = cache_key or store_id
        eval_path = predictions_root / f"{key}_evaluation.json"
        with open(eval_path, "w", encoding="utf-8") as f:
            json.dump(evaluation, f, ensure_ascii=False, indent=2, default=str)
        return True
    except Exception as exc:
        log_error(f"店铺 {store_id} 预测报告生成异常: {exc}")
        import traceback

        traceback.print_exc()
        return False
