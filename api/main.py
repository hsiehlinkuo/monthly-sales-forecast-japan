from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime
import uvicorn

from .config import settings
from .models import (
    Store,
    PredictionReport,
    BatchPredictionRequest,
    NewStoreRequest,
    NewStoreResponse,
    PredictNewStoreRequest,
    PredictNewStoreResponse
)
from .services import (
    get_all_stores,
    get_store_by_id,
    search_stores,
    get_prediction_report,
    get_batch_predictions,
    create_new_store,
    predict_new_store
)

app = FastAPI(
    title=settings.API_TITLE,
    description=settings.API_DESCRIPTION,
    version=settings.API_VERSION
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 店铺管理接口 ====================

@app.get("/api/stores", response_model=List[Store], tags=["店铺管理"])
async def list_stores():
    """获取所有店铺列表"""
    return get_all_stores()


@app.get("/api/stores/search", response_model=List[Store], tags=["店铺管理"])
async def search_stores_endpoint(q: str = Query(..., min_length=1, description="搜索关键词")):
    """搜索店铺"""
    return search_stores(q)


@app.get("/api/stores/{store_id}", response_model=Store, tags=["店铺管理"])
async def get_store(store_id: str):
    """根据店铺ID获取店铺信息"""
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail=f"店铺 {store_id} 不存在")
    return store


# ==================== 预测报告接口 ====================

@app.get("/api/prediction/{store_id}", response_model=PredictionReport, tags=["预测报告"])
async def get_prediction(store_id: str):
    """
    获取店铺预测报告
    
    - 如果报告已存在，直接返回
    - 如果报告不存在，自动生成（可能需要几分钟）
    - 如果正在生成中，返回状态信息
    """
    report = get_prediction_report(store_id)
    
    if not report:
        raise HTTPException(status_code=404, detail=f"店铺 {store_id} 的预测报告不存在且生成失败")
    
    return report


@app.post("/api/prediction/batch", response_model=List[PredictionReport], tags=["预测报告"])
async def batch_prediction(request: BatchPredictionRequest):
    """
    批量获取预测报告
    
    注意：如果某个店铺的报告不存在，会自动生成，可能需要较长时间
    """
    if not request.storeIds:
        raise HTTPException(status_code=400, detail="storeIds 不能为空")
    return get_batch_predictions(request.storeIds)


@app.post("/api/prediction/{store_id}/generate", tags=["预测报告"])
async def trigger_prediction_generation(store_id: str, background_tasks: BackgroundTasks):
    """
    触发预测报告生成（异步）
    
    - 立即返回，后台生成报告
    - 适用于需要主动触发生成的场景
    """
    from .services import generate_prediction_report, check_has_reflections, PREDICTIONS_ROOT
    
    # 检查报告是否已存在
    evaluation_path = PREDICTIONS_ROOT / f"{store_id}_evaluation.json"
    annual_report_path = PREDICTIONS_ROOT / f"{store_id}_annual_report.json"
    
    if evaluation_path.exists() or annual_report_path.exists():
        return {
            "message": "预测报告已存在",
            "store_id": store_id,
            "status": "exists"
        }
    
    # 检查是否有reflection文件
    has_reflections = check_has_reflections(store_id)
    
    # 后台生成
    background_tasks.add_task(generate_prediction_report, store_id)
    
    return {
        "message": "预测报告生成任务已启动，请稍后查询结果",
        "store_id": store_id,
        "status": "generating",
        "has_reflections": has_reflections,
        "estimated_time": "5-10分钟" if has_reflections else "10-15分钟"
    }


@app.get("/api/prediction/{store_id}/status", tags=["预测报告"])
async def check_prediction_status(store_id: str):
    """
    检查预测报告状态
    
    返回：
    - exists: 报告已存在
    - generating: 正在生成中
    - not_found: 报告不存在且未在生成
    """
    from .services import generating_reports, PREDICTIONS_ROOT
    
    # 检查报告是否存在
    evaluation_path = PREDICTIONS_ROOT / f"{store_id}_evaluation.json"
    annual_report_path = PREDICTIONS_ROOT / f"{store_id}_annual_report.json"
    
    if evaluation_path.exists() or annual_report_path.exists():
        return {
            "store_id": store_id,
            "status": "exists",
            "message": "预测报告已存在"
        }
    
    # 检查是否正在生成
    if store_id in generating_reports:
        start_time = generating_reports[store_id]
        elapsed = (datetime.now() - start_time).total_seconds()
        return {
            "store_id": store_id,
            "status": "generating",
            "message": "预测报告正在生成中",
            "elapsed_seconds": int(elapsed)
        }
    
    return {
        "store_id": store_id,
        "status": "not_found",
        "message": "预测报告不存在"
    }


# ==================== 新店铺预测接口 ====================

@app.post("/api/new-stores", response_model=NewStoreResponse, tags=["新店铺预测"])
async def create_new_store_position(request: NewStoreRequest):
    """创建新的店铺位置"""
    return create_new_store(request)


@app.post("/api/new-stores/{position_id}/predict", response_model=PredictNewStoreResponse, tags=["新店铺预测"])
async def predict_new_store_sales(position_id: str, request: PredictNewStoreRequest):
    """为新店铺位置生成销量预测"""
    result = predict_new_store(position_id, request)
    if not result:
        raise HTTPException(status_code=404, detail=f"位置 {position_id} 不存在")
    return result


@app.get("/", tags=["系统"])
async def root():
    """API根路径"""
    return {
        "message": "店铺定位与销量预测系统 API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", tags=["系统"])
async def health_check():
    """健康检查"""
    from .config import settings
    
    path_status = settings.validate_paths()
    all_ok = all(path_status.values())
    
    return {
        "status": "healthy" if all_ok else "degraded",
        "paths": path_status,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
