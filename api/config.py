"""
API配置文件
"""
import os
from pathlib import Path
from typing import Optional

class Settings:
    """API配置"""
    
    # API基础配置
    API_TITLE: str = "店铺定位与销量预测系统"
    API_DESCRIPTION: str = "Store Location and Sales Prediction System API"
    API_VERSION: str = "1.0.0"
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    
    # CORS配置
    CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "*").split(",")
    
    # 项目路径
    PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
    DATA_ROOT: Path = PROJECT_ROOT / "data"
    RESULTS_ROOT: Path = PROJECT_ROOT / "results"
    
    # 数据文件路径
    TRAFFIC_CSV: Path = DATA_ROOT / "raw" / "traffic" / "matched_with_meshdata_results.csv"
    SHOP_INFO_XLSX: Path = DATA_ROOT / "raw" / "shop_info.xlsx"
    PREDICTIONS_DIR: Path = RESULTS_ROOT / "predictions"
    
    # 日志配置
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def validate_paths(cls) -> dict:
        """验证关键路径是否存在"""
        paths = {
            "DATA_ROOT": cls.DATA_ROOT.exists(),
            "RESULTS_ROOT": cls.RESULTS_ROOT.exists(),
            "TRAFFIC_CSV": cls.TRAFFIC_CSV.exists(),
            "PREDICTIONS_DIR": cls.PREDICTIONS_DIR.exists(),
        }
        return paths


settings = Settings()
