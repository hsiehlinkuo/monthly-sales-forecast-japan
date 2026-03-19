from pydantic import BaseModel, ConfigDict, Field
from typing import Any, Dict, List, Optional, Union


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
        str_strip_whitespace = True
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
    sales_level_in_the_next_month: Optional[int] = Field(
        None, alias="sales level in the next month", description="下一月预测等级"
    )
    reasoning_of_the_sales_in_the_next_month: List[str] = Field(
        default_factory=list,
        alias="reasoning of the sales in the next month",
        description="原始推理过程",
    )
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
    actual_sales_from_level: Optional[float] = Field(
        None, description="从等级转换的实际销量（日元）"
    )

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
    predict_results_initial: List[PredictResultInitial] = Field(
        ..., description="初始预测结果数组"
    )
    predict_results_with_reflection: List[PredictResultWithReflection] = Field(
        ..., description="反思预测结果数组"
    )
    predict_results_with_sales: List[PredictResultWithSales] = Field(
        ..., description="销量预测结果数组"
    )


class BatchPredictionRequest(BaseModel):
    """批量预测请求模型"""

    storeIds: List[str] = Field(..., min_length=1, description="店铺ID数组")


class Task1ErrorMetrics(BaseModel):
    """Task1前端误差指标"""

    mae: float = Field(0.0, description="平均绝对误差")
    mape: float = Field(0.0, description="平均绝对百分比误差")
    wmape: float = Field(0.0, description="加权平均绝对百分比误差")


class Task1MonthlyDataItem(BaseModel):
    """Task1月度结果条目"""

    month: str = Field(..., description="月份")
    predictionSales: float = Field(..., description="预测销量")
    actualSales: Optional[float] = Field(None, description="实际销量")
    reasoning: List[str] = Field(default_factory=list, description="推理过程")


class Task1PredictionReportFrontend(BaseModel):
    """Task1前端预测报告响应"""

    storeId: str = Field(..., description="店铺ID")
    storeName: str = Field(..., description="店铺名称")
    errorMetrics: Task1ErrorMetrics = Field(..., description="误差指标")
    monthlyData: List[Task1MonthlyDataItem] = Field(default_factory=list, description="月度数据")
    generatedAt: str = Field(..., description="生成时间")
    status: Optional[str] = Field(None, description="报告状态（ready/generating）")
    message: Optional[str] = Field(None, description="状态说明")
    isPlaceholder: Optional[bool] = Field(None, description="是否为占位报告")
    hasReflections: Optional[bool] = Field(None, description="是否已有反思数据（生成中）")
    estimatedTime: Optional[str] = Field(None, description="预计生成耗时（生成中）")


class Task1PredictionLifecycleResponse(BaseModel):
    """Task1预测生命周期状态响应"""

    store_id: str = Field(..., description="店铺ID")
    status: str = Field(..., description="状态")
    message: Optional[str] = Field(None, description="状态说明")
    elapsed_seconds: Optional[int] = Field(None, description="已耗时秒数")
    has_reflections: Optional[bool] = Field(None, description="是否已有反思数据")
    estimated_time: Optional[str] = Field(None, description="预估耗时")


class Task1PredictNowResponse(BaseModel):
    """Task1实时预测响应"""

    store_id: str = Field(..., description="店铺ID")
    status: str = Field(..., description="状态")
    message: Optional[str] = Field(None, description="状态说明")
    evaluation: Optional[Dict[str, Any]] = Field(None, description="预测评估结果")


class Task1RunSummary(BaseModel):
    """Task1运行摘要"""

    run_id: str = Field(..., description="运行ID")
    created_at: Optional[str] = Field(None, description="创建时间")
    updated_at: Optional[str] = Field(None, description="更新时间")
    shop_id: Optional[str] = Field(None, description="店铺ID")
    shop_name: Optional[str] = Field(None, description="店铺名称")
    mode: Optional[str] = Field(None, description="运行模式")
    status: str = Field(..., description="运行状态")
    stage_count: int = Field(..., ge=0, description="阶段总数")
    completed_stage_count: int = Field(..., ge=0, description="已完成阶段数")


class Task1RunsListResponse(BaseModel):
    """Task1运行列表响应"""

    total: int = Field(..., ge=0, description="总数")
    limit: int = Field(..., ge=1, description="分页大小")
    offset: int = Field(..., ge=0, description="分页偏移")
    runs: List[Task1RunSummary] = Field(default_factory=list, description="运行列表")


class Task1RunManifestResponse(BaseModel):
    """Task1运行manifest响应"""

    model_config = ConfigDict(extra="allow")

    run_id: Optional[str] = Field(None, description="运行ID")
    created_at: Optional[str] = Field(None, description="创建时间")
    shop_id: Optional[str] = Field(None, description="店铺ID")
    shop_name: Optional[str] = Field(None, description="店铺名称")
    mode: Optional[str] = Field(None, description="运行模式")


class Task1RunStageProgress(BaseModel):
    """Task1单阶段进度"""

    status: Optional[str] = Field(None, description="阶段状态")
    duration_sec: Optional[float] = Field(None, description="阶段耗时（秒）")
    metrics: Dict[str, Any] = Field(default_factory=dict, description="阶段指标")
    error: Optional[str] = Field(None, description="阶段错误")
    updated_at: Optional[str] = Field(None, description="更新时间")


class Task1RunProgressResponse(BaseModel):
    """Task1运行进度响应"""

    run_id: Optional[str] = Field(None, description="运行ID")
    updated_at: Optional[str] = Field(None, description="更新时间")
    stages: Dict[str, Task1RunStageProgress] = Field(default_factory=dict, description="阶段进度")


class Task1RunEventsResponse(BaseModel):
    """Task1运行事件响应"""

    run_id: str = Field(..., description="运行ID")
    total: int = Field(..., ge=0, description="事件总数")
    limit: int = Field(..., ge=1, description="返回数量")
    offset: int = Field(..., ge=0, description="偏移量")
    events: List[Dict[str, Any]] = Field(default_factory=list, description="事件列表")


class Task1RunCheckpointItem(BaseModel):
    """Task1断点摘要"""

    stage: str = Field(..., description="阶段名")
    file: str = Field(..., description="文件名")
    size_bytes: int = Field(..., ge=0, description="文件大小")
    updated_at: str = Field(..., description="更新时间")


class Task1RunCheckpointsResponse(BaseModel):
    """Task1断点列表响应"""

    run_id: str = Field(..., description="运行ID")
    count: int = Field(..., ge=0, description="断点数量")
    checkpoints: List[Task1RunCheckpointItem] = Field(default_factory=list, description="断点列表")


class Task1RunCheckpointDetailResponse(BaseModel):
    """Task1断点详情响应（阶段快照，结构随阶段而变化）"""

    model_config = ConfigDict(extra="allow")


class Task1RunsOverviewFailedRun(BaseModel):
    """Task1最近失败运行摘要"""

    run_id: str = Field(..., description="运行ID")
    shop_id: Optional[str] = Field(None, description="店铺ID")
    shop_name: Optional[str] = Field(None, description="店铺名称")
    status: Optional[str] = Field(None, description="运行状态")
    failed_stage: Optional[str] = Field(None, description="失败阶段")
    failed_error: Optional[str] = Field(None, description="失败原因")
    failed_at: Optional[str] = Field(None, description="失败时间")


class Task1RunsOverviewActiveJob(BaseModel):
    """Task1活跃预测任务摘要"""

    store_id: str = Field(..., description="店铺ID")
    elapsed_seconds: int = Field(..., ge=0, description="已运行秒数")


class Task1StageDurationMetric(BaseModel):
    """Task1阶段耗时统计"""

    samples: int = Field(..., ge=0, description="样本数")
    avg_sec: float = Field(..., ge=0, description="平均耗时")
    p95_sec: float = Field(..., ge=0, description="P95耗时")
    max_sec: float = Field(..., ge=0, description="最大耗时")


class Task1RunsOverviewResponse(BaseModel):
    """Task1运行总览响应"""

    scan_limit: int = Field(..., ge=1, description="扫描上限")
    shop_id_filter: Optional[str] = Field(None, description="店铺过滤条件")
    total_runs: int = Field(..., ge=0, description="扫描到的运行数")
    status_counts: Dict[str, int] = Field(default_factory=dict, description="状态统计")
    latest_run: Optional[Task1RunSummary] = Field(None, description="最近一次运行")
    latest_failed_run: Optional[Task1RunsOverviewFailedRun] = Field(None, description="最近失败运行")
    key_stage_metrics: Dict[str, Task1StageDurationMetric] = Field(
        default_factory=dict,
        description="关键阶段耗时统计",
    )
    active_prediction_jobs: List[Task1RunsOverviewActiveJob] = Field(
        default_factory=list,
        description="当前活跃预测任务",
    )


class Task1RunTimelineItem(BaseModel):
    """Task1时间线条目"""

    run_id: str = Field(..., description="运行ID")
    created_at: Optional[str] = Field(None, description="创建时间")
    updated_at: Optional[str] = Field(None, description="更新时间")
    shop_id: Optional[str] = Field(None, description="店铺ID")
    shop_name: Optional[str] = Field(None, description="店铺名称")
    mode: Optional[str] = Field(None, description="运行模式")
    status: str = Field(..., description="运行状态")
    stage_count: int = Field(..., ge=0, description="阶段总数")
    completed_stage_count: int = Field(..., ge=0, description="已完成阶段数")
    failed_stage: Optional[str] = Field(None, description="失败阶段")
    failed_error: Optional[str] = Field(None, description="失败原因")
    total_duration_sec: Optional[float] = Field(None, ge=0, description="总耗时（秒）")


class Task1FailureSummaryItem(BaseModel):
    """Task1失败摘要条目"""

    run_id: str = Field(..., description="运行ID")
    shop_id: Optional[str] = Field(None, description="店铺ID")
    shop_name: Optional[str] = Field(None, description="店铺名称")
    failed_stage: Optional[str] = Field(None, description="失败阶段")
    failed_error: Optional[str] = Field(None, description="失败原因")
    failed_at: Optional[str] = Field(None, description="失败时间")
    updated_at: Optional[str] = Field(None, description="更新时间")


class Task1RunsDashboardResponse(BaseModel):
    """Task1运行看板响应（单页聚合）"""

    scan_limit: int = Field(..., ge=1, description="扫描运行上限")
    recent_limit: int = Field(..., ge=1, description="时间线条目上限")
    shop_id_filter: Optional[str] = Field(None, description="店铺过滤条件")
    overview: Task1RunsOverviewResponse = Field(..., description="总览数据")
    timeline: List[Task1RunTimelineItem] = Field(default_factory=list, description="最近运行时间线")
    failure_summary: List[Task1FailureSummaryItem] = Field(default_factory=list, description="失败摘要")


class Task1PredictionProcessRun(BaseModel):
    """Task1过程视图中的最近运行信息"""

    run_id: str = Field(..., description="运行ID")
    status: str = Field(..., description="运行状态")
    created_at: Optional[str] = Field(None, description="创建时间")
    updated_at: Optional[str] = Field(None, description="更新时间")
    mode: Optional[str] = Field(None, description="运行模式")


class Task1PredictionProcessResponse(BaseModel):
    """Task1单接口过程聚合响应"""

    store_id: str = Field(..., description="店铺ID")
    lifecycle: Task1PredictionLifecycleResponse = Field(..., description="报告生命周期状态")
    report: Optional[Task1PredictionReportFrontend] = Field(
        None,
        description="预测报告（生成中可能为占位报告）",
    )
    latest_run: Optional[Task1PredictionProcessRun] = Field(None, description="最近一次运行信息")
    progress: Optional[Task1RunProgressResponse] = Field(None, description="最近运行进度")
    events: Optional[Task1RunEventsResponse] = Field(None, description="最近运行事件")
    checkpoints: Optional[Task1RunCheckpointsResponse] = Field(None, description="最近运行checkpoint")
    poll_after_seconds: int = Field(3, ge=1, description="建议轮询间隔（秒）")
