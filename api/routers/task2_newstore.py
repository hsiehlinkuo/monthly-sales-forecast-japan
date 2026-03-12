from fastapi import APIRouter, HTTPException
from task2_newstore_prediction.models.store import NewStoreRequest, PredictionResult
from task2_newstore_prediction.utils.converter import convert_frontend_to_backend
import os
from typing import Optional, TYPE_CHECKING

# 使用TYPE_CHECKING避免运行时导入
if TYPE_CHECKING:
    from task2_newstore_prediction.services.prediction_service import NewStorePredictionService

router = APIRouter()

# 全局服务实例
_prediction_service: Optional["NewStorePredictionService"] = None
_service_error: Optional[str] = None


def get_prediction_service() -> "NewStorePredictionService":
    """
    获取预测服务实例（延迟初始化）
    
    使用延迟初始化避免在模块加载时就失败
    """
    global _prediction_service, _service_error
    
    if _prediction_service is not None:
        return _prediction_service
    
    if _service_error is not None:
        raise HTTPException(
            status_code=503,
            detail=f"预测服务初始化失败: {_service_error}"
        )
    
    try:
        # 延迟导入，只在真正需要时才加载torch等重依赖
        from task2_newstore_prediction.services.prediction_service import NewStorePredictionService
        
        # 检查必需的环境变量
        mapbox_token = os.getenv("MAPBOX_TOKEN")
        openai_api_key = os.getenv("OPENAI_API_KEY")
        
        if not mapbox_token:
            raise ValueError("MAPBOX_TOKEN 环境变量未设置")
        
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY 环境变量未设置")
        
        # 初始化服务
        _prediction_service = NewStorePredictionService(
            mapbox_token=mapbox_token,
            openai_api_key=openai_api_key,
            openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.gptsapi.net/v1"),
            faiss_index_path=os.getenv("FAISS_INDEX_PATH", "vector_db/faiss_index.faiss"),
            metadata_path=os.getenv("METADATA_PATH", "vector_db/store_metadata.csv")
        )
        
        return _prediction_service
        
    except Exception as e:
        _service_error = str(e)
        raise HTTPException(
            status_code=503,
            detail=f"预测服务初始化失败: {str(e)}"
        )


@router.post("/predict", response_model=PredictionResult)
async def predict_new_store(request: NewStoreRequest):
    """
    新店铺销量预测

    流程：
    1. 下载卫星图
    2. SatCLIP特征提取
    3. FAISS检索Top5相似店铺（相同店舗立地）
    4. LLM多轮预测
    5. 返回预测结果
    """
    try:
        service = get_prediction_service()
        backend_data = convert_frontend_to_backend(request.dict())
        result = await service.predict(backend_data)
        return result
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@router.get("/candidate-stores/{store_location}")
async def get_candidate_stores(store_location: str):
    """获取指定店舗立地的候选店铺列表"""
    try:
        service = get_prediction_service()
        # TODO: 实现从FAISS服务获取候选店铺的逻辑
        return {
            "message": "功能开发中",
            "store_location": store_location,
            "note": "需要实现从FAISS元数据中筛选相同店舗立地的店铺"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """健康检查"""
    try:
        service = get_prediction_service()
        faiss_loaded = service.faiss_service is not None and service.faiss_service.index is not None
        
        return {
            "status": "healthy",
            "faiss_loaded": faiss_loaded,
            "faiss_index_size": service.faiss_service.index.ntotal if faiss_loaded else 0
        }
    except HTTPException as e:
        return {
            "status": "unhealthy",
            "error": e.detail
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
