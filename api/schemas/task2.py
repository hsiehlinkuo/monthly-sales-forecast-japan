from typing import Any, Dict, List, Optional

from pydantic import AliasChoices, BaseModel, Field, field_validator


class Characteristics(BaseModel):
    """店铺特征模型"""

    population: int = Field(..., gt=0, description="人口数量")
    storeLocation: str = Field(
        ...,
        min_length=1,
        validation_alias=AliasChoices("storeLocation", "店舗立地"),
        description="店铺位置（住宅/商业/郊外/车站前）",
    )
    storeType: str = Field(
        ...,
        min_length=1,
        validation_alias=AliasChoices("storeType", "店舗タイプ"),
        description="店铺类型（1:建筑/2:路边）",
    )
    complexFacilities: str = Field(
        ...,
        min_length=1,
        validation_alias=AliasChoices("complexFacilities", "複合施設"),
        description="复合设施（有/无）",
    )
    parkingAvailable: str = Field(
        ...,
        min_length=1,
        validation_alias=AliasChoices("parkingAvailable", "駐車場有無"),
        description="停车场有无（有/无）",
    )
    storefrontArea: float = Field(
        ...,
        gt=0,
        validation_alias=AliasChoices("storefrontArea", "店頭売り場面積"),
        description="店面销售面积（平方米）",
    )
    rent: float = Field(
        ...,
        gt=0,
        validation_alias=AliasChoices("rent", "家賃（税抜）"),
        description="房租（日元）",
    )
    frontageWidth: Optional[float] = Field(
        default=None,
        ge=0,
        validation_alias=AliasChoices("frontageWidth", "storefrontWidth", "店舗間口幅"),
        description="店舗間口幅",
    )
    buildingArea1F: Optional[float] = Field(
        default=None,
        ge=0,
        validation_alias=AliasChoices("buildingArea1F", "buildingAreaFirstFloor", "建物面積１Ｆ"),
        description="建物面積１Ｆ",
    )
    deliveryTime: Optional[float] = Field(
        default=None,
        ge=0,
        validation_alias=AliasChoices("deliveryTime", "宅配時長"),
        description="宅配時長",
    )
    businessHours: Optional[float] = Field(
        default=None,
        ge=0,
        validation_alias=AliasChoices("businessHours", "営業時長"),
        description="営業時長",
    )
    laundryAttached: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("laundryAttached", "laundry", "ランドリー併設"),
        description="ランドリー併設",
    )
    hotShowcase: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("hotShowcase", "ホットショーケース"),
        description="ホットショーケース",
    )

    @field_validator(
        "storeLocation",
        "storeType",
        "complexFacilities",
        "parkingAvailable",
        "laundryAttached",
        "hotShowcase",
        mode="before",
    )
    @classmethod
    def _strip_and_validate_non_empty_text(cls, value):
        if value is None:
            return None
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
    other: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("other", "others", "その他"),
        description="その他",
    )
    sportsLeisure: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("sportsLeisure", "スポーツ・レジャー"),
        description="スポーツ・レジャー",
    )
    medicalWelfare: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("medicalWelfare", "医療・福祉"),
        description="医療・福祉",
    )
    entertainmentServices: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("entertainmentServices", "娯楽・サービス"),
        description="娯楽・サービス",
    )
    religionFuneral: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("religionFuneral", "宗教・葬祭"),
        description="宗教・葬祭",
    )
    hotelTourism: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("hotelTourism", "宿泊・観光業"),
        description="宿泊・観光業",
    )
    retailSales: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("retailSales", "小売・販売業"),
        description="小売・販売業",
    )
    craftArt: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("craftArt", "工芸・美術"),
        description="工芸・美術",
    )
    constructionArchitecture: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("constructionArchitecture", "建設・建築業"),
        description="建設・建築業",
    )
    informationTechnology: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("informationTechnology", "情報通信・IT"),
        description="情報通信・IT",
    )
    educationCultureResearch: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("educationCultureResearch", "教育・文化・研究"),
        description="教育・文化・研究",
    )
    environmentEnergy: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("environmentEnergy", "環境・エネルギー"),
        description="環境・エネルギー",
    )
    beautyFashion: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("beautyFashion", "美容・ファッション"),
        description="美容・ファッション",
    )
    governmentPublic: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("governmentPublic", "行政・公共機関"),
        description="行政・公共機関",
    )
    manufacturingProcessing: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("manufacturingProcessing", "製造・加工業"),
        description="製造・加工業",
    )
    agricultureForestryFisheries: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("agricultureForestryFisheries", "農林水産業"),
        description="農林水産業",
    )
    transportLogistics: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("transportLogistics", "運輸・物流業"),
        description="運輸・物流業",
    )
    financeRealEstate: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("financeRealEstate", "金融・保険・不動産"),
        description="金融・保険・不動産",
    )
    foodService: int = Field(
        0,
        ge=0,
        validation_alias=AliasChoices("foodService", "飲食・外食業"),
        description="飲食・外食業",
    )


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
