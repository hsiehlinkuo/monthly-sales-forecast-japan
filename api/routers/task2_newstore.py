from fastapi import APIRouter, HTTPException, Query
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
        openai_base_url = os.getenv("OPENAI_BASE_URL")
        openai_model = os.getenv("OPENAI_MODEL")
        
        if not mapbox_token:
            raise ValueError("MAPBOX_TOKEN 环境变量未设置")
        
        if not openai_api_key:
            raise ValueError("OPENAI_API_KEY 环境变量未设置")
        
        if not openai_base_url:
            raise ValueError("OPENAI_BASE_URL 环境变量未设置")
        
        if not openai_model:
            raise ValueError("OPENAI_MODEL 环境变量未设置")
        
        # 初始化服务
        _prediction_service = NewStorePredictionService(
            mapbox_token=mapbox_token,
            openai_api_key=openai_api_key,
            openai_base_url=openai_base_url,
            openai_model=openai_model,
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


@router.get("/predictions/{store_id}")
async def get_prediction_result(store_id: str):
    """
    获取指定店铺的预测结果
    
    Args:
        store_id: 店铺ID（例如：NS_20260313213821）
        
    Returns:
        保存的预测结果JSON
    """
    import json
    from pathlib import Path
    
    try:
        result_file = Path(f"results/task2_predictions/{store_id}.json")
        
        if not result_file.exists():
            raise HTTPException(
                status_code=404,
                detail=f"未找到店铺 {store_id} 的预测结果"
            )
        
        with open(result_file, 'r', encoding='utf-8') as f:
            result_data = json.load(f)
        
        return result_data
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"读取预测结果失败: {str(e)}"
        )


@router.get("/predictions")
async def list_prediction_results(
    limit: int = Query(default=10, ge=1, le=100, description="返回数量限制"),
    offset: int = Query(default=0, ge=0, description="偏移量")
):
    """
    获取所有预测结果列表
    
    Args:
        limit: 返回数量限制（默认10，范围1-100）
        offset: 偏移量（默认0）
        
    Returns:
        预测结果列表
    """
    import json
    from pathlib import Path
    
    try:
        results_dir = Path("results/task2_predictions")
        
        if not results_dir.exists():
            return {
                "total": 0,
                "limit": limit,
                "offset": offset,
                "predictions": []
            }
        
        # 获取所有JSON文件
        json_files = sorted(
            results_dir.glob("*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True  # 最新的在前
        )
        
        total = len(json_files)
        
        # 分页
        paginated_files = json_files[offset:offset + limit]
        
        predictions = []
        for file_path in paginated_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 只返回摘要信息
                predictions.append({
                    "store_id": data["prediction_info"]["store_id"],
                    "prediction_time": data["prediction_info"]["prediction_time"],
                    "top1_prediction": data["prediction_results"]["top1_prediction"],
                    "location": data["input_data"]["location"],
                    "store_location": data["input_data"]["characteristics"].get("store_location")
                })
            except Exception as e:
                print(f"读取文件 {file_path} 失败: {e}")
                continue
        
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "predictions": predictions
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取预测结果列表失败: {str(e)}"
        )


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
