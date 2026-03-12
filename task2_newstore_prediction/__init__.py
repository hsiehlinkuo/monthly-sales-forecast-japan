# 新店铺预测服务
# 延迟导入，避免在导入模块时就加载重依赖（如torch）

# 只导出模型类，这些不依赖torch
from .models.store import NewStoreRequest, PredictionResult, SimilarStore

# 服务类使用延迟导入，只在实际使用时才加载
def _lazy_import_services():
    """延迟导入服务类，避免启动时加载torch等重依赖"""
    from .services.satellite_service import SatelliteImageService
    from .services.clip_service import CLIPEmbeddingService
    from .services.faiss_service import FAISSVectorService
    from .services.llm_service import LLMPredictionService
    from .services.prediction_service import NewStorePredictionService
    
    return {
        "SatelliteImageService": SatelliteImageService,
        "CLIPEmbeddingService": CLIPEmbeddingService,
        "FAISSVectorService": FAISSVectorService,
        "LLMPredictionService": LLMPredictionService,
        "NewStorePredictionService": NewStorePredictionService,
    }

__all__ = [
    "NewStoreRequest",
    "PredictionResult",
    "SimilarStore",
    "_lazy_import_services",
]
