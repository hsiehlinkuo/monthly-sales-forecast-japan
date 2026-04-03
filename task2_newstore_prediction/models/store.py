from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class POICounts(BaseModel):
    """POI统计 - 支持驼峰和蛇形命名"""
    model_config = ConfigDict(populate_by_name=True)
    
    office: int = Field(0, description="办公")
    industrial_logistics: int = Field(0, alias="industrialLogistics", description="工业物流")
    education_culture: int = Field(0, alias="educationCulture", description="教育文化")
    tourism: int = Field(0, description="旅游")
    retail_dining: int = Field(0, alias="retailDining", description="零售餐饮")


class StoreCharacteristics(BaseModel):
    """店铺特征 - 支持驼峰和蛇形命名"""
    model_config = ConfigDict(populate_by_name=True)
    
    population: int = Field(..., description="人口")
    store_location: str = Field(..., alias="storeLocation", description="店舗立地 (住宅/商业/郊外/车站前)")
    store_type: str = Field(..., alias="storeType", description="店舗タイプ (1=Building/2=Roadside)")
    complex_facilities: str = Field(..., alias="complexFacilities", description="複合施設 (有/无)")
    parking_available: str = Field(..., alias="parkingAvailable", description="駐車場有無 (有/无)")
    storefront_area: float = Field(..., alias="storefrontArea", description="店頭売り場面積")
    rent: float = Field(..., description="家賃（税抜）")


class NewStoreRequest(BaseModel):
    """新店铺预测请求 - 支持驼峰和蛇形命名"""
    model_config = ConfigDict(populate_by_name=True)
    
    latitude: float = Field(..., description="纬度")
    longitude: float = Field(..., description="经度")
    characteristics: StoreCharacteristics = Field(..., description="店铺特征")
    poi_counts: POICounts = Field(default_factory=POICounts, alias="poiCounts", description="POI统计")


class NewStoreRequestLegacy(BaseModel):
    """旧版API格式（向后兼容）"""
    lat: float = Field(..., description="纬度")
    lon: float = Field(..., description="经度")
    store_location: str = Field(..., description="店舗立地")
    store_type: str = Field(..., description="店舗タイプ")
    complex_facilities: bool = Field(..., description="複合施設")
    parking: bool = Field(..., description="駐車場有無")
    storefront_area: float = Field(..., description="店頭売り場面積")
    rent: float = Field(..., description="家賃（税抜）")


class StoreVector(BaseModel):
    """店铺向量"""
    store_id: str
    image_embedding: list[float]  # 512维
    poi_features: list[float]  # 10维
    store_attributes: list[float]  # 9维

    @property
    def full_vector(self) -> list[float]:
        """返回完整的531维向量"""
        return self.image_embedding + self.poi_features + self.store_attributes


class SimilarStore(BaseModel):
    """相似店铺"""
    store_id: str
    store_name: str
    similarity_score: float
    avg_sales: float
    satellite_image_path: str
    predicted_sales: Optional[float] = None  # LLM基于此店铺的预测值
    ml_reference_prediction: Optional[float] = None  # RF相似店筛选阶段的ML参考值
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    # 详细特征（从metadata获取，用于LLM prompt）
    population: Optional[int] = None
    store_location: Optional[str] = None
    store_type: Optional[str] = None
    complex_facilities: Optional[str] = None
    parking: Optional[str] = None
    storefront_area: Optional[float] = None
    rent: Optional[float] = None
    poi_office: Optional[int] = None
    poi_industrial: Optional[int] = None
    poi_education: Optional[int] = None
    poi_retail: Optional[int] = None
    poi_tourism: Optional[int] = None


class PredictionResult(BaseModel):
    """预测结果"""
    new_store_id: str
    prediction_time: Optional[str] = None
    top1_prediction: float  # 基于最相似店铺的预测
    top2_avg: float  # 前2个店铺预测的平均值
    top3_avg: float  # 前3个店铺预测的平均值
    top4_avg: float  # 前4个店铺预测的平均值
    top5_avg: float  # 前5个店铺预测的平均值
    similar_stores: list[SimilarStore]  # Top5相似店铺（包含各自的预测值）
    reasoning: str  # 综合推理过程
    selection_target_prediction: Optional[float] = None
    selection_artifacts: Optional[dict] = None
