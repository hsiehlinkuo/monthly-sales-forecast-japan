from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Characteristics(BaseModel):
    """店铺特征模型"""

    population: int = Field(..., gt=0, description="人口数量")
    storeLocation: str = Field(..., min_length=1, description="店铺位置（住宅/商业/郊外/车站前）")
    storeType: str = Field(..., min_length=1, description="店铺类型（1:建筑/2:路边）")
    complexFacilities: str = Field(..., min_length=1, description="复合设施（有/无）")
    parkingAvailable: str = Field(..., min_length=1, description="停车场有无（有/无）")
    storefrontArea: float = Field(..., gt=0, description="店面销售面积（平方米）")
    rent: float = Field(..., gt=0, description="房租（日元）")

    @field_validator(
        "storeLocation",
        "storeType",
        "complexFacilities",
        "parkingAvailable",
        mode="before",
    )
    @classmethod
    def _strip_and_validate_non_empty_text(cls, value):
        text = str(value).strip() if value is not None else ""
        if not text:
            raise ValueError("字段不能为空")
        return text


class PoiCounts(BaseModel):
    """POI统计模型"""

    office: int = Field(0, ge=0, description="办公室数量")
    industrialLogistics: int = Field(0, ge=0, description="工业与物流数量")
    educationCulture: int = Field(0, ge=0, description="教育与文化数量")
    tourism: int = Field(0, ge=0, description="旅游数量")
    retailDining: int = Field(0, ge=0, description="零售和餐饮数量")


class SimilarStore(BaseModel):
    """相似店铺模型"""

    storeId: str = Field(..., description="店铺ID")
    similarity: float = Field(..., description="相似度")


class NewStoreRequest(BaseModel):
    """新店铺请求模型"""

    latitude: float = Field(..., ge=-90, le=90, description="纬度")
    longitude: float = Field(..., ge=-180, le=180, description="经度")
    characteristics: Characteristics = Field(..., description="店铺特征信息")
    poiCounts: PoiCounts = Field(default_factory=PoiCounts, description="POI统计信息")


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


class SimilarStoreAPI(BaseModel):
    """API返回的相似店铺格式 - 适配前端期望"""

    store_id: str = Field(..., description="店铺ID")
    store_name: str = Field(..., description="店铺名称")
    latitude: float = Field(default=0.0, description="纬度")
    longitude: float = Field(default=0.0, description="经度")
    avg_sales: Optional[float] = Field(None, description="店铺基线销量（兼容前端报告页）")
    predicted_sales: Optional[float] = Field(None, description="基于该参考店铺的预测值（兼容字段）")
    rank: Optional[int] = Field(None, description="参考店铺排名（1-based）")
    baseline: Optional[float] = Field(None, description="Baseline列（后端直出）")
    prediction: Optional[float] = Field(None, description="Prediction列（后端直出）")
    cumulative_avg: Optional[float] = Field(None, description="Cumulative Avg列（后端直出）")
    cumulative_error: Optional[float] = Field(None, description="Cumulative Error %列（后端直出）")
    cumulative_error_pct: Optional[float] = Field(None, description="Cumulative Error %别名（后端直出）")
    baseline_sales: Optional[float] = Field(None, description="Baseline列别名（后端直出）")
    prediction_sales: Optional[float] = Field(None, description="Prediction列别名（后端直出）")
    cumulative_average: Optional[float] = Field(None, description="Cumulative Avg列别名（后端直出）")


class NewStorePredictionAPIResponse(BaseModel):
    """新店铺预测API响应 - 适配前端期望格式"""

    similar_stores: List[SimilarStoreAPI] = Field(..., description="相似店铺列表")
    top1_prediction: float = Field(..., description="Top1预测值")
    top2_avg: float = Field(..., description="Top2平均值")
    top3_avg: float = Field(..., description="Top3平均值（兼容前端报告页）")
    top4_avg: float = Field(..., description="Top4平均值（兼容前端报告页）")
    top5_avg: float = Field(..., description="Top5平均值（兼容前端报告页）")


class PredictionReportAPI(BaseModel):
    """预测报告API响应 - 适配前端期望格式"""

    storeId: str = Field(..., description="店铺ID")
    storeName: str = Field(..., description="店铺名称")
    errorMetrics: Dict[str, float] = Field(..., description="误差指标")
    monthlyData: List[Dict[str, Any]] = Field(..., description="月度数据")
    generatedAt: str = Field(..., description="生成时间")


class Task2CandidateStoresResponse(BaseModel):
    """候选店铺接口响应"""

    store_location: str = Field(..., description="标准化后的店舗立地")
    requested_store_location: str = Field(..., description="原始请求店舗立地")
    count: int = Field(..., ge=0, description="候选店铺数量")
    candidates: List[Dict[str, Any]] = Field(default_factory=list, description="候选店铺数据")
    degraded_mode: Optional[bool] = Field(None, description="是否使用降级路径")
    service_initialized: Optional[bool] = Field(None, description="预测服务是否已初始化")
    mode: Optional[str] = Field(None, description="候选查询模式")
    note: Optional[str] = Field(None, description="附加说明")


class Task2PredictionListItemLocation(BaseModel):
    """预测列表中的位置字段"""

    latitude: float = Field(..., description="纬度")
    longitude: float = Field(..., description="经度")


class Task2PredictionListItem(BaseModel):
    """预测列表条目"""

    store_id: str = Field(..., description="新店铺ID")
    prediction_time: str = Field(..., description="预测时间")
    top1_prediction: float = Field(..., description="Top1预测值")
    location: Task2PredictionListItemLocation = Field(..., description="店铺位置")
    store_location: Optional[str] = Field(None, description="店舗立地")


class Task2PredictionListResponse(BaseModel):
    """预测列表接口响应"""

    total: int = Field(..., ge=0, description="总数量")
    limit: int = Field(..., ge=1, description="分页大小")
    offset: int = Field(..., ge=0, description="分页偏移")
    predictions: List[Task2PredictionListItem] = Field(default_factory=list, description="预测列表")


class Task2WarmupStatus(BaseModel):
    """Task2预热状态"""

    state: str = Field(..., description="预热状态：idle/running/succeeded/failed")
    error: Optional[str] = Field(None, description="预热错误信息")
    attempts: int = Field(0, ge=0, description="预热尝试次数")
    started_at: Optional[str] = Field(None, description="开始时间")
    finished_at: Optional[str] = Field(None, description="结束时间")
    service_initialized: bool = Field(False, description="服务是否已初始化")


class Task2PredictionMetrics(BaseModel):
    """最近一次Task2预测阶段指标"""

    model_config = ConfigDict(extra="allow")

    status: Optional[str] = Field(None, description="预测状态")
    started_at: Optional[str] = Field(None, description="开始时间")
    finished_at: Optional[str] = Field(None, description="结束时间")
    total_ms: Optional[float] = Field(None, description="总耗时毫秒")
    stage_ms: Dict[str, float] = Field(default_factory=dict, description="分阶段耗时")
    new_store_id: Optional[str] = Field(None, description="新店铺ID")
    failed_stage: Optional[str] = Field(None, description="失败阶段")
    error: Optional[str] = Field(None, description="错误信息")


class Task2RuntimeStatus(BaseModel):
    """Task2运行时状态"""

    service_initialized: bool = Field(..., description="预测服务是否已初始化")
    service_initializing: Optional[bool] = Field(None, description="预测服务是否正在初始化")
    warmup: Task2WarmupStatus = Field(..., description="预热状态")
    latest_prediction_metrics: Optional[Task2PredictionMetrics] = Field(
        None,
        description="最近一次预测指标",
    )


class Task2WarmupResponse(Task2RuntimeStatus):
    """Task2预热触发接口响应"""

    started: bool = Field(..., description="本次请求是否触发了预热")


class Task2HealthResponse(Task2RuntimeStatus):
    """Task2健康检查响应"""

    status: str = Field(..., description="健康状态")
    faiss_loaded: Optional[bool] = Field(None, description="FAISS索引是否已加载")
    faiss_index_size: Optional[int] = Field(None, description="FAISS索引规模")
    mode: Optional[str] = Field(None, description="健康检查模式")
    missing_files: Optional[List[str]] = Field(None, description="缺失文件列表")
    error: Optional[str] = Field(None, description="错误信息")
