from typing import List, Optional

from api.logger import log_warning

from .runtime import (
    PROJECT_ROOT,
    PREDICTIONS_ROOT,
    REFLECTIONS_ROOT,
    generating_lock,
    generating_reports,
)
from .task1_components.transformers import (
    transform_report_format,
    transform_report_to_frontend_format,
)
from .task1_components.report_generation import (
    check_has_reflections as _check_has_reflections_impl,
    generate_prediction_report as _generate_prediction_report_impl,
    generate_prediction_report_async as _generate_prediction_report_async_impl,
)
from .task1_components.report_loading import (
    load_prediction_report as _load_prediction_report_impl,
)

# 导入任务1的API适配器
try:
    from task1_monthly_prediction.api_adapter import (
        PredictionWorkflowError,
        quick_predict_async,
        run_prediction_async,
    )

    TASK1_AVAILABLE = True
except ImportError as e:
    log_warning(f"无法导入任务1模块: {e}")
    TASK1_AVAILABLE = False
    PredictionWorkflowError = RuntimeError
    quick_predict_async = None
    run_prediction_async = None


def check_has_reflections(store_id: str) -> bool:
    return _check_has_reflections_impl(store_id=store_id, reflections_root=REFLECTIONS_ROOT)


def generate_prediction_report(
    store_id: str,
    skip_train: Optional[bool] = None,
    *,
    input_code: str | None = None,
) -> bool:
    return _generate_prediction_report_impl(
        store_id=store_id,
        project_root=PROJECT_ROOT,
        check_has_reflections_fn=check_has_reflections,
        input_code=input_code,
        skip_train=skip_train,
    )


async def generate_prediction_report_async(
    store_id: str,
    skip_train: Optional[bool] = None,
    *,
    cache_key: str | None = None,
    input_code: str | None = None,
) -> bool:
    return await _generate_prediction_report_async_impl(
        store_id=store_id,
        task1_available=TASK1_AVAILABLE,
        quick_predict_async_fn=quick_predict_async,
        fallback_generate_fn=generate_prediction_report,
        check_has_reflections_fn=check_has_reflections,
        predictions_root=PREDICTIONS_ROOT,
        cache_key=cache_key,
        input_code=input_code,
        skip_train=skip_train,
    )


def load_prediction_report(
    store_id: str,
    auto_generate: bool = True,
    *,
    cache_key: str | None = None,
) -> Optional[dict]:
    return _load_prediction_report_impl(
        store_id=store_id,
        auto_generate=auto_generate,
        predictions_root=PREDICTIONS_ROOT,
        cache_key=cache_key,
        transform_report_format_fn=transform_report_format,
        generating_lock=generating_lock,
        generating_reports=generating_reports,
        generate_prediction_report_fn=generate_prediction_report,
    )


def get_prediction_report(store_id: str, *, cache_key: str | None = None) -> Optional[dict]:
    """获取店铺预测报告 - 返回前端期望格式。"""
    report_data = load_prediction_report(store_id, auto_generate=False, cache_key=cache_key)
    if report_data:
        return transform_report_to_frontend_format(report_data)
    return None


def get_batch_predictions(store_ids: List[str], *, cache_key: str | None = None) -> List[dict]:
    """批量获取预测报告 - 返回前端期望格式。"""
    reports = []
    for store_id in store_ids:
        report = get_prediction_report(store_id, cache_key=cache_key)
        if report:
            reports.append(report)
    return reports
