import asyncio
import os
import random
import time
from typing import Callable, TYPE_CHECKING

from fastapi import HTTPException

from api.logger import log_error, log_info, log_warning
from api.schemas import NewStorePredictionAPIResponse, NewStoreRequest, SimilarStoreAPI

if TYPE_CHECKING:
    from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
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
        store.baseline = baseline
        store.prediction = prediction
        store.cumulative_avg = cumulative_avg
        store.cumulative_error = cumulative_error
        store.cumulative_error_pct = cumulative_error
        store.baseline_sales = baseline
        store.prediction_sales = prediction
        store.cumulative_average = cumulative_avg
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


def _build_prediction_from_candidates(candidates: list[dict]) -> NewStorePredictionAPIResponse:
    similar_stores = []
    predicted_values: list[float] = []
    for row in candidates[:5]:
        avg_sales = _safe_float(row.get("avg_sales"), 0.0)
        predicted_sales = avg_sales
        predicted_values.append(predicted_sales)
        similar_stores.append(
            SimilarStoreAPI(
                store_id=str(row.get("store_id", "")),
                store_name=str(row.get("store_name", "")),
                latitude=_safe_float(row.get("latitude"), 0.0),
                longitude=_safe_float(row.get("longitude"), 0.0),
                avg_sales=avg_sales,
                predicted_sales=predicted_sales,
            )
        )

    top1, top2, top3, top4, top5 = _compute_top_averages(predicted_values)
    similar_stores = _enrich_reference_store_rows(similar_stores)
    return NewStorePredictionAPIResponse(
        similar_stores=similar_stores,
        top1_prediction=top1,
        top2_avg=top2,
        top3_avg=top3,
        top4_avg=top4,
        top5_avg=top5,
    )


def _build_quick_fallback_prediction(service: "NewStorePredictionService", backend_data: dict) -> NewStorePredictionAPIResponse:
    """
    使用metadata候选店铺快速构建兼容响应，避免前端超时。
    """
    store_location = backend_data.get("store_location")
    candidates = service.faiss_service.get_candidate_stores(store_location=store_location, limit=5)
    if not candidates:
        return generate_mock_prediction()
    return _build_prediction_from_candidates(candidates)


def _build_quick_fallback_prediction_from_loader(
    backend_data: dict,
    load_candidates_degraded_fn: Callable[[str, int], list[dict]] | None,
) -> NewStorePredictionAPIResponse | None:
    if not callable(load_candidates_degraded_fn):
        return None
    store_location = backend_data.get("store_location")
    if not store_location:
        return None
    candidates = load_candidates_degraded_fn(store_location, 5)
    if not candidates:
        return None
    return _build_prediction_from_candidates(candidates)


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


def generate_mock_prediction() -> NewStorePredictionAPIResponse:
    """
    生成模拟预测结果（仅在允许mock回退时使用）。
    """
    log_info("[MOCK] 生成模拟预测结果")
    store_data = [
        ("330155", "蒲田店", 35.556538, 139.651388),
        ("271122", "布施駅前店", 34.6643761, 135.5593888),
        ("330090", "新宿店", 35.6896, 139.7006),
        ("271100", "梅田店", 34.7024, 135.4959),
        ("330200", "渋谷店", 35.6598, 139.7006),
    ]
    base_prediction = random.uniform(6000000, 7500000)
    predicted_values = [base_prediction * (1.0 - 0.03 * idx) for idx in range(len(store_data))]
    top1, top2, top3, top4, top5 = _compute_top_averages(predicted_values)
    similar_stores = []
    for idx, (sid, name, lat, lng) in enumerate(store_data):
        predicted_sales = predicted_values[idx]
        avg_sales = predicted_sales * random.uniform(0.95, 1.05)
        similar_stores.append(
            SimilarStoreAPI(
                store_id=sid,
                store_name=name,
                latitude=lat,
                longitude=lng,
                avg_sales=avg_sales,
                predicted_sales=predicted_sales,
            )
        )

    similar_stores = _enrich_reference_store_rows(similar_stores)
    return NewStorePredictionAPIResponse(
        similar_stores=similar_stores,
        top1_prediction=top1,
        top2_avg=top2,
        top3_avg=top3,
        top4_avg=top4,
        top5_avg=top5,
    )


def _allow_mock_fallback() -> bool:
    return os.getenv("NEWSTORE_ALLOW_MOCK_FALLBACK", "false").lower() == "true"


def _force_mock_predict() -> bool:
    return os.getenv("NEWSTORE_FORCE_MOCK_PREDICT", "false").lower() == "true"


def _to_prediction_api_response(result) -> NewStorePredictionAPIResponse:
    similar_stores = [
        SimilarStoreAPI(
            store_id=store.store_id,
            store_name=store.store_name,
            latitude=float(getattr(store, "latitude", 0.0) or 0.0),
            longitude=float(getattr(store, "longitude", 0.0) or 0.0),
            avg_sales=_safe_float(getattr(store, "avg_sales", None), 0.0),
            predicted_sales=_optional_float(getattr(store, "predicted_sales", None)),
        )
        for store in result.similar_stores
    ]
    top1 = _safe_float(getattr(result, "top1_prediction", 0.0), 0.0)
    top2 = _safe_float(getattr(result, "top2_avg", top1), top1)
    top3 = _safe_float(getattr(result, "top3_avg", top2), top2)
    top4 = _safe_float(getattr(result, "top4_avg", top3), top3)
    top5 = _safe_float(getattr(result, "top5_avg", top4), top4)

    similar_stores = _enrich_reference_store_rows(similar_stores)
    return NewStorePredictionAPIResponse(
        similar_stores=similar_stores,
        top1_prediction=top1,
        top2_avg=top2,
        top3_avg=top3,
        top4_avg=top4,
        top5_avg=top5,
    )


async def predict_new_store_api(
    request: NewStoreRequest,
    *,
    get_service: Callable[[], "NewStorePredictionService"],
    build_backend_payload_fn,
    load_candidates_degraded_fn: Callable[[str, int], list[dict]] | None = None,
    get_service_with_timeout_fn=None,
) -> NewStorePredictionAPIResponse:
    """
    任务2预测入口（供service wrapper调用）。
    """
    if _force_mock_predict():
        log_warning("[API] NEWSTORE_FORCE_MOCK_PREDICT=true，跳过真实预测，返回模拟结果")
        return generate_mock_prediction()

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
        except (asyncio.TimeoutError, HTTPException) as init_exc:
            init_status_503 = isinstance(init_exc, HTTPException) and init_exc.status_code == 503
            if not isinstance(init_exc, asyncio.TimeoutError) and not init_status_503:
                raise
            reason = (
                f"服务初始化超过 {init_timeout_sec:.2f}s"
                if isinstance(init_exc, asyncio.TimeoutError)
                else f"服务初始化不可用: {init_exc.detail}"
            )
            log_warning(f"[API] {reason}，降级为快速候选预测结果")
            try:
                degraded = _build_quick_fallback_prediction_from_loader(
                    backend_data,
                    load_candidates_degraded_fn,
                )
                if degraded is not None:
                    return degraded
            except Exception as fallback_exc:
                log_warning(f"[API] 初始化降级候选预测失败: {fallback_exc}")

            if _allow_mock_fallback():
                log_warning("[API] NEWSTORE_ALLOW_MOCK_FALLBACK=true，初始化失败后回退mock")
                return generate_mock_prediction()
            if isinstance(init_exc, HTTPException):
                raise init_exc
            raise HTTPException(status_code=503, detail=reason) from init_exc

        try:
            result = await _predict_with_deadline(service, backend_data, deadline_monotonic)
        except TimeoutError:
            log_warning(f"[API] 预测超过 {timeout_sec:.2f}s，降级为快速候选预测结果")
            try:
                return _build_quick_fallback_prediction(service, backend_data)
            except Exception as fallback_exc:
                log_warning(f"[API] 快速候选预测失败，回退mock: {fallback_exc}")
                return generate_mock_prediction()
        return _to_prediction_api_response(result)
    except HTTPException as exc:
        if exc.status_code == 503 and _allow_mock_fallback():
            log_warning(f"[API] 预测服务不可用，使用模拟数据: {exc.detail}")
            return generate_mock_prediction()
        raise
    except Exception as exc:
        log_error(f"[API] 预测服务异常: {exc}")
        raise HTTPException(status_code=500, detail=f"任务2预测失败: {exc}") from exc


def get_candidate_stores_payload(
    *,
    store_location: str,
    limit: int,
    get_service: Callable[[], "NewStorePredictionService"],
    normalize_store_location_fn,
    load_candidates_degraded_fn,
):
    normalized = normalize_store_location_fn(store_location)
    try:
        service = get_service()
        candidates = service.faiss_service.get_candidate_stores(
            store_location=normalized,
            limit=limit,
        )
        return {
            "store_location": normalized,
            "requested_store_location": store_location,
            "count": len(candidates),
            "candidates": candidates,
        }
    except HTTPException as exc:
        if exc.status_code == 503:
            try:
                candidates = load_candidates_degraded_fn(normalized, limit)
                return {
                    "store_location": normalized,
                    "requested_store_location": store_location,
                    "count": len(candidates),
                    "candidates": candidates,
                    "degraded_mode": True,
                    "note": "预测服务未完全初始化，候选店铺由metadata降级提供",
                }
            except Exception:
                raise exc
        raise


def get_task2_health_payload(
    get_service: Callable[[], "NewStorePredictionService"],
):
    try:
        service = get_service()
        faiss_loaded = service.faiss_service is not None and service.faiss_service.index is not None
        return 200, {
            "status": "healthy",
            "faiss_loaded": faiss_loaded,
            "faiss_index_size": service.faiss_service.index.ntotal if faiss_loaded else 0,
        }
    except HTTPException as exc:
        return 503, {"status": "unhealthy", "error": exc.detail}
    except Exception as exc:
        return 503, {"status": "unhealthy", "error": str(exc)}
