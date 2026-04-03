from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from typing import List

from api.schemas import (
    BatchPredictionRequest,
    Store,
    Task1PredictNowResponse,
    Task1PredictionProcessResponse,
    Task1PredictionLifecycleResponse,
    Task1PredictionReportFrontend,
    Task1RunCheckpointsResponse,
    Task1RunCheckpointDetailResponse,
    Task1RunEventsResponse,
    Task1RunManifestResponse,
    Task1RunProgressResponse,
    Task1RunsDashboardResponse,
    Task1RunsListResponse,
    Task1RunsOverviewResponse,
)
from api.service_layer.task1_api_service import (
    batch_prediction_payload,
    get_task1_run_checkpoint_payload,
    get_task1_runs_dashboard_payload,
    get_task1_run_manifest_payload,
    get_task1_run_progress_payload,
    get_task1_runs_overview_payload,
    get_prediction_or_start_payload,
    get_prediction_process_payload,
    get_prediction_status_payload,
    get_store_payload,
    list_task1_run_checkpoints_payload,
    list_task1_run_events_payload,
    list_task1_runs_payload,
    list_stores_payload,
    predict_now_payload,
    schedule_prediction_generation,
    search_stores_payload,
)

router = APIRouter()


@router.get("/stores", response_model=List[Store])
async def list_stores():
    """获取所有店铺列表"""
    return list_stores_payload()


@router.get("/stores/search", response_model=List[Store])
async def search_stores_endpoint(q: str = Query(..., min_length=1, description="搜索关键词")):
    """搜索店铺"""
    return search_stores_payload(q)


@router.get("/stores/{store_id}", response_model=Store)
async def get_store(store_id: str):
    """根据店铺ID获取店铺信息"""
    return get_store_payload(store_id)


@router.get(
    "/prediction/{store_id}",
    response_model=Task1PredictionReportFrontend,
)
async def get_prediction(
    store_id: str,
    background_tasks: BackgroundTasks,
    input_code: str | None = Query(default=None, description="数据/Prompt选择码，如11/12/22/32/42/52"),
):
    """
    获取店铺预测报告
    """
    try:
        return get_prediction_or_start_payload(store_id, background_tasks, input_code=input_code)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"获取预测报告失败: {str(exc)}") from exc


@router.post("/prediction/batch", response_model=List[Task1PredictionReportFrontend])
async def batch_prediction(request: BatchPredictionRequest, background_tasks: BackgroundTasks):
    """
    批量获取预测报告
    """
    return batch_prediction_payload(request.storeIds, background_tasks)


@router.post("/prediction/{store_id}/generate", response_model=Task1PredictionLifecycleResponse)
async def trigger_prediction_generation(
    store_id: str,
    background_tasks: BackgroundTasks,
    input_code: str | None = Query(default=None, description="数据/Prompt选择码，如11/12/22/32/42/52"),
):
    """
    触发预测报告生成（异步）
    """
    return schedule_prediction_generation(store_id, background_tasks, input_code=input_code)


@router.get("/prediction/{store_id}/status", response_model=Task1PredictionLifecycleResponse)
async def check_prediction_status(
    store_id: str,
    input_code: str | None = Query(default=None, description="数据/Prompt选择码，如11/12/22/32/42/52"),
):
    """
    检查预测报告状态
    """
    return get_prediction_status_payload(store_id, input_code=input_code)


@router.post("/prediction/{store_id}/predict-now", response_model=Task1PredictNowResponse)
async def predict_now(
    store_id: str,
    background_tasks: BackgroundTasks,
    skip_train: bool = True,
    input_code: str | None = Query(default=None, description="数据/Prompt选择码，如11/12/22/32/42/52"),
):
    """
    实时预测 - 直接调用LangGraph工作流
    """
    try:
        return await predict_now_payload(
            store_id=store_id,
            skip_train=skip_train,
            input_code=input_code,
            background_tasks=background_tasks,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"预测异常: {str(exc)}") from exc


@router.get("/prediction/{store_id}/process", response_model=Task1PredictionProcessResponse)
async def get_prediction_process(
    store_id: str,
    background_tasks: BackgroundTasks,
    input_code: str | None = Query(default=None, description="数据/Prompt选择码，如11/12/22/32/42/52"),
    auto_start: bool = Query(default=True, description="报告不存在时是否自动触发后台生成"),
    events_limit: int = Query(default=200, ge=1, le=2000, description="事件返回上限"),
    events_offset: int = Query(default=0, ge=0, description="事件偏移量"),
):
    """
    获取店铺预测过程聚合信息（单接口）
    """
    return get_prediction_process_payload(
        store_id=store_id,
        background_tasks=background_tasks,
        input_code=input_code,
        auto_start=auto_start,
        events_limit=events_limit,
        events_offset=events_offset,
    )


@router.get("/runs", response_model=Task1RunsListResponse)
async def list_task1_runs(
    limit: int = Query(default=20, ge=1, le=200, description="返回数量限制"),
    offset: int = Query(default=0, ge=0, description="偏移量"),
    shop_id: str | None = Query(default=None, description="按店铺ID过滤"),
):
    """列出Task1运行记录（run_id）。"""
    return list_task1_runs_payload(limit=limit, offset=offset, shop_id=shop_id)


@router.get("/runs/overview", response_model=Task1RunsOverviewResponse)
async def get_task1_runs_overview(
    scan_limit: int = Query(default=100, ge=1, le=2000, description="扫描最近运行数量上限"),
    shop_id: str | None = Query(default=None, description="按店铺ID过滤"),
):
    """获取Task1运行总览（状态计数/最近失败阶段/关键耗时）。"""
    return get_task1_runs_overview_payload(scan_limit=scan_limit, shop_id=shop_id)


@router.get("/runs/dashboard", response_model=Task1RunsDashboardResponse)
async def get_task1_runs_dashboard(
    scan_limit: int = Query(default=200, ge=1, le=5000, description="扫描最近运行数量上限"),
    recent_limit: int = Query(default=20, ge=1, le=200, description="最近时间线与失败摘要数量上限"),
    shop_id: str | None = Query(default=None, description="按店铺ID过滤"),
):
    """获取Task1单页看板数据（overview + timeline + failure_summary）。"""
    return get_task1_runs_dashboard_payload(
        scan_limit=scan_limit,
        recent_limit=recent_limit,
        shop_id=shop_id,
    )


@router.get("/runs/{run_id}/manifest", response_model=Task1RunManifestResponse)
async def get_task1_run_manifest(run_id: str):
    """获取指定run的manifest。"""
    return get_task1_run_manifest_payload(run_id)


@router.get("/runs/{run_id}/progress", response_model=Task1RunProgressResponse)
async def get_task1_run_progress(run_id: str):
    """获取指定run的阶段进度。"""
    return get_task1_run_progress_payload(run_id)


@router.get("/runs/{run_id}/events", response_model=Task1RunEventsResponse)
async def list_task1_run_events(
    run_id: str,
    limit: int = Query(default=200, ge=1, le=2000, description="返回事件数量上限"),
    offset: int = Query(default=0, ge=0, description="偏移量"),
):
    """获取指定run的结构化事件。"""
    return list_task1_run_events_payload(run_id=run_id, limit=limit, offset=offset)


@router.get("/runs/{run_id}/checkpoints", response_model=Task1RunCheckpointsResponse)
async def list_task1_run_checkpoints(run_id: str):
    """列出指定run的checkpoint文件。"""
    return list_task1_run_checkpoints_payload(run_id)


@router.get("/runs/{run_id}/checkpoints/{stage}", response_model=Task1RunCheckpointDetailResponse)
async def get_task1_run_checkpoint(run_id: str, stage: str):
    """读取指定run+stage的checkpoint内容。"""
    return get_task1_run_checkpoint_payload(run_id=run_id, stage=stage)
