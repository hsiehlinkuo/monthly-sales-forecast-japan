import asyncio
import os
import time
from datetime import datetime
from typing import Callable, TYPE_CHECKING

from fastapi import HTTPException

from api.logger import log_error, log_info
from api.schemas import NewStorePredictionAPIResponse, NewStoreRequest, SimilarStoreAPI
from task2_newstore_prediction.services.prediction_components.result_persistence import (
    build_prediction_result_payload as build_task2_result_payload,
)

from .prediction_files import build_task2_frontend_payload

if TYPE_CHECKING:
    from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _round_money(value, default: int = 0) -> int:
    try:
        if value is None:
            return default
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def _optional_float(value):
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _enrich_reference_store_rows(similar_stores: list[SimilarStoreAPI]) -> list[SimilarStoreAPI]:
    """
    为前端报告表直接补齐列值：
    - rank
    - baseline / prediction / cumulative_avg
    同时补齐 *_sales / cumulative_average 别名，减少前端字段适配工作量。
    """
    running_sum = 0.0
    for idx, store in enumerate(similar_stores, start=1):
        baseline = _safe_float(getattr(store, "avg_sales", None), 0.0)
        pred_raw = getattr(store, "predicted_sales", None)
        prediction = _safe_float(pred_raw, baseline) if pred_raw is not None else baseline
        running_sum += prediction
        cumulative_avg = running_sum / idx
        if cumulative_avg == 0:
            cumulative_error = 0.0
        else:
            cumulative_error = min(abs((prediction - cumulative_avg) / cumulative_avg) * 100.0, 35.0)

        store.rank = idx
        store.baseline = _round_money(baseline)
        store.prediction = _round_money(prediction)
        store.cumulative_avg = _round_money(cumulative_avg)
        store.cumulative_error = cumulative_error
        store.cumulative_error_pct = cumulative_error
        store.baseline_sales = _round_money(baseline)
        store.prediction_sales = _round_money(prediction)
        store.cumulative_average = _round_money(cumulative_avg)
    return similar_stores


def _compute_top_averages(values: list[float]) -> tuple[float, float, float, float, float]:
    if not values:
        return (0.0, 0.0, 0.0, 0.0, 0.0)

    running_sum = 0.0
    avgs: list[float] = []
    for idx, value in enumerate(values, start=1):
        running_sum += value
        avgs.append(running_sum / idx)

    while len(avgs) < 5:
        avgs.append(avgs[-1])
    return avgs[0], avgs[1], avgs[2], avgs[3], avgs[4]


def _predict_timeout_seconds() -> float:
    raw = os.getenv("NEWSTORE_PREDICT_TIMEOUT_SEC", "540")
    try:
        timeout = float(raw)
    except (TypeError, ValueError):
        timeout = 540.0
    return timeout if timeout > 0 else 540.0


def _service_init_timeout_seconds(total_timeout: float) -> float:
    raw = os.getenv("NEWSTORE_INIT_TIMEOUT_SEC", "8")
    try:
        init_timeout = float(raw)
    except (TypeError, ValueError):
        init_timeout = 8.0
    if init_timeout <= 0:
        init_timeout = 8.0
    return min(total_timeout, init_timeout)


async def _predict_with_deadline(service, backend_data: dict, deadline_monotonic: float):
    """
    兼容不同 service.predict 签名，优先传入 deadline_monotonic。
    """
    remaining = deadline_monotonic - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("预测阶段超时：无剩余预算")
    try:
        return await asyncio.wait_for(
            service.predict(backend_data, deadline_monotonic=deadline_monotonic),
            timeout=remaining,
        )
    except TypeError as exc:
        if "deadline_monotonic" not in str(exc):
            raise
        remaining = deadline_monotonic - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("预测阶段超时：无剩余预算") from exc
        try:
            return await asyncio.wait_for(
                service.predict(backend_data),
                timeout=remaining,
            )
        except asyncio.TimeoutError as timeout_exc:
            raise TimeoutError(f"预测超过剩余超时预算 {remaining:.2f}s") from timeout_exc
    except asyncio.TimeoutError as timeout_exc:
        raise TimeoutError(f"预测超过剩余超时预算 {remaining:.2f}s") from timeout_exc


def _to_prediction_api_response(result) -> NewStorePredictionAPIResponse:
    similar_stores = [
        SimilarStoreAPI(
            store_id=store.store_id,
            store_name=store.store_name,
            latitude=float(getattr(store, "latitude", 0.0) or 0.0),
            longitude=float(getattr(store, "longitude", 0.0) or 0.0),
            avg_sales=_round_money(getattr(store, "avg_sales", None)),
            predicted_sales=(
                _round_money(getattr(store, "predicted_sales", None))
                if getattr(store, "predicted_sales", None) is not None
                else None
            ),
        )
        for store in result.similar_stores
    ]
    top1 = _round_money(getattr(result, "top1_prediction", 0.0), 0)
    top2 = _round_money(getattr(result, "top2_avg", top1), top1)
    top3 = _round_money(getattr(result, "top3_avg", top2), top2)
    top4 = _round_money(getattr(result, "top4_avg", top3), top3)
    top5 = _round_money(getattr(result, "top5_avg", top4), top4)

    similar_stores = _enrich_reference_store_rows(similar_stores)
    return NewStorePredictionAPIResponse(
        store_id=getattr(result, "new_store_id", None),
        prediction_time=getattr(result, "prediction_time", None) or datetime.now().isoformat(),
        similar_stores=similar_stores,
        top1_prediction=top1,
        top2_avg=top2,
        top3_avg=top3,
        top4_avg=top4,
        top5_avg=top5,
        reasoning=str(getattr(result, "reasoning", "") or ""),
    )


def _to_prediction_report_response(result, backend_data: dict) -> NewStorePredictionAPIResponse:
    raw_payload = build_task2_result_payload(
        result=result,
        request_data=backend_data,
        satellite_image_path=None,
    )
    report_payload = build_task2_frontend_payload(raw_payload)
    return NewStorePredictionAPIResponse(**report_payload)


async def predict_new_store_api(
    request: NewStoreRequest,
    *,
    get_service: Callable[[], "NewStorePredictionService"],
    build_backend_payload_fn,
    get_service_with_timeout_fn=None,
) -> NewStorePredictionAPIResponse:
    """
    任务2预测入口（供service wrapper调用）。
    """
    log_info(f"[API] 收到预测请求，storeLocation={request.characteristics.storeLocation}")
    try:
        backend_data = build_backend_payload_fn(request)
        log_info(f"[API] 转换后数据，store_location={backend_data.get('store_location')}")
        timeout_sec = _predict_timeout_seconds()
        deadline_monotonic = time.monotonic() + timeout_sec

        init_timeout_sec = _service_init_timeout_seconds(timeout_sec)
        try:
            if callable(get_service_with_timeout_fn):
                service = await get_service_with_timeout_fn(init_timeout_sec)
            else:
                service = await asyncio.wait_for(asyncio.to_thread(get_service), timeout=init_timeout_sec)
        except asyncio.TimeoutError as init_exc:
            raise HTTPException(
                status_code=503,
                detail=f"预测服务初始化超过 {init_timeout_sec:.2f}s",
            ) from init_exc

        try:
            result = await _predict_with_deadline(service, backend_data, deadline_monotonic)
        except TimeoutError as exc:
            raise HTTPException(
                status_code=504,
                detail=f"任务2预测超时: {exc}",
            ) from exc
        return _to_prediction_report_response(result, backend_data)
    except HTTPException as exc:
        raise
    except Exception as exc:
        log_error(f"[API] 预测服务异常: {exc}")
        raise HTTPException(status_code=500, detail=f"任务2预测失败: {exc}") from exc
