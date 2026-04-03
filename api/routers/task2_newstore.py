from fastapi import APIRouter, HTTPException, Query

from typing import List

from api.schemas import NewStorePredictionAPIResponse, NewStoreRequest, Task2PredictionListItem
from api.service_layer.task2_service import (
    delete_prediction_result_payload,
    get_prediction_result_payload,
    get_prediction_service as _get_prediction_service,
    list_prediction_results_payload,
    predict_new_store_api,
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


@router.get("/predictions/{store_id}", response_model=NewStorePredictionAPIResponse)
async def get_prediction_result(store_id: str):
    """
    获取指定店铺的预测结果
    """
    return get_prediction_result_payload(store_id)


@router.delete("/predictions/{store_id}")
async def delete_prediction_result(store_id: str):
    """
    删除指定店铺的预测结果
    """
    return delete_prediction_result_payload(store_id)


@router.get("/predictions", response_model=List[Task2PredictionListItem])
async def list_prediction_results(
    limit: int = Query(default=10, ge=1, le=100, description="返回数量限制"),
    offset: int = Query(default=0, ge=0, description="偏移量"),
):
    """
    获取所有预测结果列表
    """
    return list_prediction_results_payload(limit=limit, offset=offset)
