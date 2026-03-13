from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


# ==================== 店铺相关模型 ====================

class Store(BaseModel):
    """店铺信息模型"""
    storeId: str = Field(..., description="店铺ID")
    storeName: str = Field(..., description="店铺名称")
    latitude: float = Field(..., description="纬度")
    longitude: float = Field(..., description="经度")
    address: Optional[str] = Field(None, description="地址（可能为空）")
    prefecture: Optional[str] = Field(None, description="都道府县（可能为空）")
    city: Optional[str] = Field(None, description="城市（可能为空）")
    
    class Config:
        json_schema_extra = {
            "example": {
                "storeId": "271122",
                "storeName": "島之内店",
                "latitude": 34.6717565,
                "longitude": 135.5092977,
                "address": None,
                "prefecture": None,
                "city": None
            }
        }


# ==================== 预测报告相关模型 ====================

class Metrics(BaseModel):
    """指标模型"""
    count: int = Field(..., description="样本数量")
    qwk: float = Field(..., description="二次加权Kappa系数")
    accuracy: float = Field(..., description="准确率")
    mae: float = Field(..., description="平均绝对误差")
    mape: float = Field(..., description="平均绝对百分比误差")
    wmape: float = Field(..., description="加权平均绝对百分比误差")


class TrainResult(BaseModel):
    """训练结果模型"""
    month: str = Field(..., description="当前月份")
    next_month: str = Field(..., description="下一月份")
    predicted_level: Optional[int] = Field(None, description="预测等级")
    actual_level: Optional[int] = Field(None, description="实际等级")
    error: Optional[int] = Field(None, description="误差值")
    is_correct: Optional[bool] = Field(None, description="预测是否正确")
    
    class Config:
        # 自动转换类型
        str_strip_whitespace = True
        # 允许从int转换为str
        coerce_numbers_to_str = True


class PredictResultInitial(BaseModel):
    """初始预测结果模型"""
    month: str = Field(..., description="当前月份")
    next_month: str = Field(..., description="预测月份")
    predicted_level: Optional[int] = Field(None, description="预测等级")
    reasoning: List[str] = Field(default_factory=list, description="推理过程")
    actual_level: Optional[int] = Field(None, description="实际等级")
    
    class Config:
        str_strip_whitespace = True
        coerce_numbers_to_str = True


class RawResponse(BaseModel):
    """原始响应模型"""
    next_month: Optional[str] = Field(None, alias="next month", description="下一月份")
    sales_level_in_the_next_month: Optional[int] = Field(None, alias="sales level in the next month", description="下一月预测等级")
    reasoning_of_the_sales_in_the_next_month: List[str] = Field(default_factory=list, alias="reasoning of the sales in the next month", description="原始推理过程")
    raw_response: Optional[str] = Field(None, description="原始响应字符串")
    parse_error: Optional[bool] = Field(None, description="解析错误标志")

    class Config:
        populate_by_name = True
        str_strip_whitespace = True
        coerce_numbers_to_str = True


class PredictResultWithReflection(BaseModel):
    """反思预测结果模型"""
    month: str = Field(..., description="当前月份")
    next_month: str = Field(..., description="预测月份")
    predicted_level: Optional[int] = Field(None, description="预测等级")
    reasoning: List[str] = Field(default_factory=list, description="推理过程")
    actual_level: Optional[int] = Field(None, description="实际等级")
    raw_response: Optional[RawResponse] = Field(None, description="原始响应对象")
    
    class Config:
        str_strip_whitespace = True
        coerce_numbers_to_str = True


class PredictResultWithSales(BaseModel):
    """销量预测结果模型"""
    month: str = Field(..., description="当前月份")
    next_month: str = Field(..., description="预测月份")
    predicted_level: Optional[int] = Field(None, description="预测等级")
    actual_level: Optional[int] = Field(None, description="实际等级")
    predicted_sales: Optional[float] = Field(None, description="预测销量（日元）")
    actual_sales: Optional[float] = Field(None, description="实际销量（日元）")
    actual_sales_from_level: Optional[float] = Field(None, description="从等级转换的实际销量（日元）")
    
    class Config:
        str_strip_whitespace = True
        coerce_numbers_to_str = True


class PredictionReport(BaseModel):
    """预测报告模型"""
    shop_id: str = Field(..., description="店铺ID")
    shop_name: str = Field(..., description="店铺名称")
    train_metrics: Metrics = Field(..., description="训练指标")
    predict_initial_metrics: Metrics = Field(..., description="初始预测指标")
    predict_reflection_metrics: Metrics = Field(..., description="反思预测指标")
    train_results: List[TrainResult] = Field(..., description="训练结果数组")
    predict_results_initial: List[PredictResultInitial] = Field(..., description="初始预测结果数组")
    predict_results_with_reflection: List[PredictResultWithReflection] = Field(..., description="反思预测结果数组")
    predict_results_with_sales: List[PredictResultWithSales] = Field(..., description="销量预测结果数组")


class BatchPredictionRequest(BaseModel):
    """批量预测请求模型"""
    storeIds: List[str] = Field(..., min_length=1, description="店铺ID数组")


# ==================== 新店铺预测相关模型 ====================

class Characteristics(BaseModel):
    """店铺特征模型"""
    population: int = Field(..., description="人口数量")
    storeLocation: str = Field(..., description="店铺位置（住宅/商业/郊外/车站前）")
    storeType: str = Field(..., description="店铺类型（1:建筑/2:路边）")
    complexFacilities: str = Field(..., description="复合设施（有/无）")
    parkingAvailable: str = Field(..., description="停车场有无（有/无）")
    storefrontArea: float = Field(..., description="店面销售面积（平方米）")
    rent: float = Field(..., description="房租（日元）")


class PoiCounts(BaseModel):
    """POI统计模型"""
    office: int = Field(..., description="办公室数量")
    industrialLogistics: int = Field(..., description="工业与物流数量")
    educationCulture: int = Field(..., description="教育与文化数量")
    tourism: int = Field(..., description="旅游数量")
    retailDining: int = Field(..., description="零售和餐饮数量")


class SimilarStore(BaseModel):
    """相似店铺模型"""
    storeId: str = Field(..., description="店铺ID")
    similarity: float = Field(..., description="相似度")


class NewStoreRequest(BaseModel):
    """新店铺请求模型"""
    latitude: float = Field(..., description="纬度")
    longitude: float = Field(..., description="经度")
    characteristics: Characteristics = Field(..., description="店铺特征信息")
    poiCounts: PoiCounts = Field(..., description="POI统计信息")


class NewStoreResponse(BaseModel):
    """新店铺响应模型"""
    positionId: str = Field(..., description="位置ID")
    latitude: float = Field(..., description="纬度")
    longitude: float = Field(..., description="经度")
    characteristics: Characteristics = Field(..., description="店铺特征信息")
    poiCounts: PoiCounts = Field(..., description="POI统计信息")
    similarStores: List[SimilarStore] = Field(..., description="相似店铺列表")
    createdAt: str = Field(..., description="创建时间")


class PredictNewStoreRequest(BaseModel):
    """新店铺预测请求模型"""
    characteristics: Characteristics = Field(..., description="店铺特征信息")
    poiCounts: PoiCounts = Field(..., description="POI统计信息")


class ErrorMetrics(BaseModel):
    """误差指标模型"""
    mae: float = Field(..., description="平均绝对误差")
    mape: float = Field(..., description="平均绝对百分比误差")
    wmape: float = Field(..., description="加权平均绝对百分比误差")


class MonthlyData(BaseModel):
    """月度数据模型"""
    month: str = Field(..., description="月份")
    predictionSales: float = Field(..., description="预测销量")
    actualSales: Optional[float] = Field(None, description="实际销量（新店铺为null）")
    reasoning: List[str] = Field(..., description="推理过程")


class PredictNewStoreResponse(BaseModel):
    """新店铺预测响应模型"""
    positionId: str = Field(..., description="位置ID")
    predictedSales: List[float] = Field(..., description="月度预测销量数组（12个月）")
    confidence: float = Field(..., description="预测置信度")
    similarStoreIds: List[str] = Field(..., description="使用的相似店铺ID")
    errorMetrics: ErrorMetrics = Field(..., description="误差指标")
    monthlyData: List[MonthlyData] = Field(..., description="月度数据数组")
    finalPredictionSales: float = Field(..., description="排名第二的累积平均值")
    generatedAt: str = Field(..., description="生成时间")
