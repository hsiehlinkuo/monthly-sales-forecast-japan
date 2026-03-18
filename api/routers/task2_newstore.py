from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from api.schemas import (
    NewStorePredictionAPIResponse,
    NewStoreRequest,
    Task2CandidateStoresResponse,
    Task2HealthResponse,
    Task2PredictionListResponse,
    Task2RuntimeStatus,
    Task2WarmupResponse,
)
from api.service_layer.task2_service import (
    get_candidate_stores_payload,
    get_prediction_result_payload,
    get_prediction_service as _get_prediction_service,
    get_task2_health_payload,
    get_task2_runtime_status,
    list_prediction_results_payload,
    predict_new_store_api,
    start_task2_warmup,
)

router = APIRouter()


def get_prediction_service():
    """
    兼容入口：保留历史patch路径 `api.routers.task2_newstore.get_prediction_service`。
    """
    return _get_prediction_service()


@router.post("/predict", response_model=NewStorePredictionAPIResponse)
async def predict_new_store(request: NewStoreRequest):
    """
    新店铺销量预测
    """
    try:
        return await predict_new_store_api(request, get_service=get_prediction_service)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"预测失败: {exc}") from exc


@router.get(
    "/candidate-stores/{store_location}",
    response_model=Task2CandidateStoresResponse,
    response_model_exclude_none=True,
)
async def get_candidate_stores(
    store_location: str,
    limit: int = Query(default=200, ge=1, le=2000, description="返回候选店铺数量上限"),
):
    """
    获取指定店舗立地的候选店铺列表
    """
    try:
        return get_candidate_stores_payload(
            store_location=store_location,
            limit=limit,
            get_service=get_prediction_service,
            use_lightweight_probe=True,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/predictions/{store_id}")
async def get_prediction_result(store_id: str):
    """
    获取指定店铺的预测结果
    """
    return get_prediction_result_payload(store_id)


@router.get("/predictions", response_model=Task2PredictionListResponse)
async def list_prediction_results(
    limit: int = Query(default=10, ge=1, le=100, description="返回数量限制"),
    offset: int = Query(default=0, ge=0, description="偏移量"),
):
    """
    获取所有预测结果列表
    """
    return list_prediction_results_payload(limit=limit, offset=offset)


@router.get("/health", response_model=Task2HealthResponse)
async def health_check():
    """
    健康检查
    """
    status_code, payload = get_task2_health_payload(
        get_service=get_prediction_service,
        use_lightweight_probe=True,
    )
    if status_code == 200:
        return payload
    return JSONResponse(status_code=status_code, content=payload)


@router.post("/warmup", response_model=Task2WarmupResponse)
async def warmup_task2(force: bool = Query(default=False, description="是否强制重新预热")):
    started = start_task2_warmup(force=force, background=True)
    payload = {"started": started}
    payload.update(get_task2_runtime_status())
    return Task2WarmupResponse.model_validate(payload)


@router.get("/runtime", response_model=Task2RuntimeStatus)
async def runtime_status():
    return get_task2_runtime_status()
