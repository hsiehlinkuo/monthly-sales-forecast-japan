import os
import random
from typing import Callable, TYPE_CHECKING

from fastapi import HTTPException

from api.logger import log_error, log_info, log_warning
from api.schemas import NewStorePredictionAPIResponse, NewStoreRequest, SimilarStoreAPI

if TYPE_CHECKING:
    from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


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
    similar_stores = [
        SimilarStoreAPI(store_id=sid, store_name=name, latitude=lat, longitude=lng)
        for sid, name, lat, lng in store_data
    ]
    base_prediction = random.uniform(6000000, 7500000)
    return NewStorePredictionAPIResponse(
        similar_stores=similar_stores,
        top1_prediction=base_prediction,
        top2_avg=base_prediction * 0.95,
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
        )
        for store in result.similar_stores
    ]
    return NewStorePredictionAPIResponse(
        similar_stores=similar_stores,
        top1_prediction=result.top1_prediction,
        top2_avg=result.top2_avg,
    )


async def predict_new_store_api(
    request: NewStoreRequest,
    *,
    get_service: Callable[[], "NewStorePredictionService"],
    build_backend_payload_fn,
) -> NewStorePredictionAPIResponse:
    """
    任务2预测入口（供service wrapper调用）。
    """
    if _force_mock_predict():
        log_warning("[API] NEWSTORE_FORCE_MOCK_PREDICT=true，跳过真实预测，返回模拟结果")
        return generate_mock_prediction()

    log_info(f"[API] 收到预测请求，storeLocation={request.characteristics.storeLocation}")
    try:
        service = get_service()
        backend_data = build_backend_payload_fn(request)
        log_info(f"[API] 转换后数据，store_location={backend_data.get('store_location')}")
        result = await service.predict(backend_data)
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
