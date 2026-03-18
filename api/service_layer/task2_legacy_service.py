from datetime import datetime
from typing import List, Optional

from api.schemas import (
    NewStoreRequest,
    NewStoreResponse,
    PredictNewStoreRequest,
    PredictNewStoreResponse,
    SimilarStore,
)

from .runtime import new_stores_db


def create_new_store(request: NewStoreRequest) -> NewStoreResponse:
    """创建新的店铺位置（兼容旧接口流程）。"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    position_id = f"pos_{timestamp}"
    similar_stores = find_similar_stores(request.latitude, request.longitude)

    response = NewStoreResponse(
        positionId=position_id,
        latitude=request.latitude,
        longitude=request.longitude,
        characteristics=request.characteristics,
        poiCounts=request.poiCounts,
        similarStores=similar_stores,
        createdAt=datetime.now().isoformat() + "Z",
    )
    new_stores_db[position_id] = response
    return response


def find_similar_stores(latitude: float, longitude: float) -> List[SimilarStore]:
    """查找相似店铺（简化版本）。"""
    _ = (latitude, longitude)
    return [
        SimilarStore(storeId="330155", similarity=0.85),
        SimilarStore(storeId="271122", similarity=0.78),
    ]


def predict_new_store(
    position_id: str, request: PredictNewStoreRequest
) -> Optional[PredictNewStoreResponse]:
    """为新店铺位置生成销量预测（兼容旧接口流程）。"""
    _ = request
    if position_id not in new_stores_db:
        return None

    predicted_sales = [
        18000,
        17500,
        19000,
        18500,
        20000,
        19500,
        21000,
        20500,
        19000,
        18500,
        20000,
        19500,
    ]

    monthly_data = []
    for i, sales in enumerate(predicted_sales, 1):
        month = f"2024{i:02d}"
        monthly_data.append(
            {
                "month": month,
                "predictionSales": sales,
                "actualSales": None,
                "reasoning": [f"基于相似店铺的历史数据预测第{i}个月"],
            }
        )

    return PredictNewStoreResponse(
        positionId=position_id,
        predictedSales=predicted_sales,
        confidence=0.82,
        similarStoreIds=["330155", "271122"],
        errorMetrics={"mae": 1623.45, "mape": 0.0856, "wmape": 0.0812},
        monthlyData=monthly_data,
        finalPredictionSales=19250.0,
        generatedAt=datetime.now().isoformat() + "Z",
    )
