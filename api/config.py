"""
API配置文件 - 统一配置管理
"""
import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# 加载根目录的.env文件
root_env = Path(__file__).resolve().parent.parent / ".env"
if root_env.exists():
    load_dotenv(root_env)


class Settings:
    """API配置 - 从根目录.env加载所有配置"""
    
    def __init__(self):
        # ============================================
        # API基础配置
        # ============================================
        self.API_TITLE: str = "店铺销量预测系统"
        self.API_DESCRIPTION: str = "包含月度销量预测和新店铺预测两个功能"
        self.API_VERSION: str = "2.0.0"
        self.API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
        self.API_PORT: int = int(os.getenv("API_PORT", "8000"))
        self.API_RELOAD: bool = os.getenv("API_RELOAD", "false").lower() == "true"
        
        # CORS配置
        self.CORS_ORIGINS: list = os.getenv("CORS_ORIGINS", "*").split(",")
        
        # ============================================
        # 任务1：月度销量预测配置
        # ============================================
        self.LLM_API_KEY: Optional[str] = os.getenv("LLM_API_KEY")
        self.LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
        self.LLM_MODEL: str = os.getenv("LLM_MODEL", "deepseek-chat")
        
        # ============================================
        # 任务2：新店铺预测配置
        # ============================================
        self.MAPBOX_TOKEN: Optional[str] = os.getenv("MAPBOX_TOKEN")
        self.OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
        self.OPENAI_BASE_URL: Optional[str] = os.getenv("OPENAI_BASE_URL")
        self.OPENAI_MODEL: Optional[str] = os.getenv("OPENAI_MODEL")
        self.FAISS_INDEX_PATH: str = os.getenv("FAISS_INDEX_PATH", "vector_db/faiss_index.faiss")
        self.METADATA_PATH: str = os.getenv("METADATA_PATH", "vector_db/store_metadata.csv")
        
        # ============================================
        # 项目路径配置
        # ============================================
        self.PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
        self.DATA_ROOT: Path = self.PROJECT_ROOT / os.getenv("DATA_PATH", "data")
        self.RESULTS_ROOT: Path = self.PROJECT_ROOT / os.getenv("RESULTS_PATH", "results")
        
        # 数据文件路径
        self.TRAFFIC_CSV: Path = self.DATA_ROOT / "raw" / "traffic" / "matched_with_meshdata_results.csv"
        self.SHOP_INFO_XLSX: Path = self.DATA_ROOT / "raw" / "shop_info.xlsx"
        self.PREDICTIONS_DIR: Path = self.RESULTS_ROOT / "predictions"
        
        # 日志配置
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    def validate_paths(self) -> dict:
        """验证关键路径是否存在"""
        paths = {
            "DATA_ROOT": self.DATA_ROOT.exists(),
            "RESULTS_ROOT": self.RESULTS_ROOT.exists(),
            "PREDICTIONS_DIR": self.PREDICTIONS_DIR.exists(),
        }
        return paths
    
    def validate_required_config(self) -> dict:
        """验证必需的配置项"""
        config_status = {
            "LLM_API_KEY": bool(self.LLM_API_KEY),
            "MAPBOX_TOKEN": bool(self.MAPBOX_TOKEN),
            "OPENAI_API_KEY": bool(self.OPENAI_API_KEY),
        }
        return config_status


settings = Settings()
