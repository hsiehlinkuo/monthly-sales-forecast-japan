import json
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Optional

from api.logger import log_error, log_info


def _report_paths(store_id: str, predictions_root: Path):
    evaluation_path = predictions_root / f"{store_id}_evaluation.json"
    annual_report_path = predictions_root / f"{store_id}_annual_report.json"
    report_path = evaluation_path if evaluation_path.exists() else annual_report_path
    return evaluation_path, annual_report_path, report_path


def _load_and_transform(report_path: Path, transform_report_format_fn: Callable[[dict], dict]):
    with open(report_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return transform_report_format_fn(data)


def load_prediction_report(
    store_id: str,
    *,
    auto_generate: bool,
    predictions_root: Path,
    transform_report_format_fn: Callable[[dict], dict],
    generating_lock,
    generating_reports: Dict[str, datetime],
    generate_prediction_report_fn: Callable[[str], bool],
) -> Optional[dict]:
    """
    加载预测报告；在允许时可触发同步生成。
    """
    try:
        evaluation_path, annual_report_path, report_path = _report_paths(store_id, predictions_root)

        if report_path.exists():
            try:
                return _load_and_transform(report_path, transform_report_format_fn)
            except Exception as exc:
                log_error(f"加载预测报告失败 {store_id}: {exc}")
                import traceback

                traceback.print_exc()
                if auto_generate:
                    log_info("尝试重新生成报告...")
                else:
                    return None

        if auto_generate:
            with generating_lock:
                if store_id in generating_reports:
                    return {
                        "shop_id": store_id,
                        "shop_name": "生成中...",
                        "status": "generating",
                        "message": "预测报告正在生成中，请稍后再试",
                    }
                generating_reports[store_id] = datetime.now()

            try:
                log_info(f"店铺 {store_id} 的预测报告不存在，开始生成...")
                success = generate_prediction_report_fn(store_id)
                if success:
                    _, _, generated_report_path = _report_paths(store_id, predictions_root)
                    if generated_report_path.exists():
                        return _load_and_transform(
                            generated_report_path, transform_report_format_fn
                        )

                    log_error(
                        f"报告生成成功但文件不存在: {evaluation_path} / {annual_report_path}"
                    )
                    return None

                log_error(f"店铺 {store_id} 预测报告生成失败")
                return None
            finally:
                with generating_lock:
                    generating_reports.pop(store_id, None)

        return None
    except Exception as exc:
        log_error(f"load_prediction_report异常 {store_id}: {exc}")
        import traceback

        traceback.print_exc()
        return None
