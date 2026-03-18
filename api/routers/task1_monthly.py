from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from typing import List
from datetime import datetime

router = APIRouter()


@router.get("/stores")
async def list_stores():
    """获取所有店铺列表"""
    from api.services import get_all_stores
    return get_all_stores()


@router.get("/stores/search")
async def search_stores_endpoint(q: str = Query(..., min_length=1, description="搜索关键词")):
    """搜索店铺"""
    from api.services import search_stores
    return search_stores(q)


@router.get("/stores/{store_id}")
async def get_store(store_id: str):
    """根据店铺ID获取店铺信息"""
    from api.services import get_store_by_id
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail=f"店铺 {store_id} 不存在")
    return store


@router.get("/prediction/{store_id}")
async def get_prediction(store_id: str):
    """
    获取店铺预测报告

    - 如果报告已存在，直接返回
    - 如果报告不存在，自动生成（可能需要几分钟）
    - 如果正在生成中，返回状态信息
    """
    try:
        from api.services import get_prediction_report
        report = get_prediction_report(store_id)

        if not report:
            raise HTTPException(status_code=404, detail=f"店铺 {store_id} 的预测报告不存在且生成失败")

        return report
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"获取预测报告失败: {str(e)}")


@router.post("/prediction/batch")
async def batch_prediction(request: dict):
    """
    批量获取预测报告

    注意：如果某个店铺的报告不存在，会自动生成，可能需要较长时间
    """
    from api.services import get_batch_predictions
    store_ids = request.get("storeIds", [])
    if not store_ids:
        raise HTTPException(status_code=400, detail="storeIds 不能为空")
    return get_batch_predictions(store_ids)


@router.post("/prediction/{store_id}/generate")
async def trigger_prediction_generation(store_id: str, background_tasks: BackgroundTasks):
    """
    触发预测报告生成（异步）

    - 立即返回，后台生成报告
    - 适用于需要主动触发生成的场景
    """
    from api.services import generate_prediction_report_async, check_has_reflections, PREDICTIONS_ROOT

    # 检查报告是否已存在
    evaluation_path = PREDICTIONS_ROOT / f"{store_id}_evaluation.json"
    annual_report_path = PREDICTIONS_ROOT / f"{store_id}_annual_report.json"

    if evaluation_path.exists() or annual_report_path.exists():
        return {
            "message": "预测报告已存在",
            "store_id": store_id,
            "status": "exists"
        }

    # 检查是否有reflection文件
    has_reflections = check_has_reflections(store_id)

    # 后台生成 - 使用异步版本
    async def generate_task():
        await generate_prediction_report_async(store_id)
    
    background_tasks.add_task(generate_task)

    return {
        "message": "预测报告生成任务已启动，请稍后查询结果",
        "store_id": store_id,
        "status": "generating",
        "has_reflections": has_reflections,
        "estimated_time": "5-10分钟" if has_reflections else "10-15分钟"
    }


@router.get("/prediction/{store_id}/status")
async def check_prediction_status(store_id: str):
    """
    检查预测报告状态

    返回：
    - exists: 报告已存在
    - generating: 正在生成中
    - not_found: 报告不存在且未在生成
    """
    from api.services import generating_reports, PREDICTIONS_ROOT

    # 检查报告是否存在
    evaluation_path = PREDICTIONS_ROOT / f"{store_id}_evaluation.json"
    annual_report_path = PREDICTIONS_ROOT / f"{store_id}_annual_report.json"

    if evaluation_path.exists() or annual_report_path.exists():
        return {
            "store_id": store_id,
            "status": "exists",
            "message": "预测报告已存在"
        }

    # 检查是否正在生成
    if store_id in generating_reports:
        start_time = generating_reports[store_id]
        elapsed = (datetime.now() - start_time).total_seconds()
        return {
            "store_id": store_id,
            "status": "generating",
            "message": "预测报告正在生成中",
            "elapsed_seconds": int(elapsed)
        }

    return {
        "store_id": store_id,
        "status": "not_found",
        "message": "预测报告不存在"
    }


@router.post("/prediction/{store_id}/predict-now")
async def predict_now(store_id: str, skip_train: bool = True):
    """
    实时预测 - 直接调用LangGraph工作流
    
    - 不保存到文件，直接返回预测结果
    - 适用于需要即时预测的场景
    - skip_train: 是否跳过训练阶段（默认True，使用已有反思记录）
    
    注意：此接口可能需要几分钟才能返回结果
    """
    from api.services import TASK1_AVAILABLE
    
    if not TASK1_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="任务1模块不可用，请使用 /prediction/{store_id}/generate 接口"
        )
    
    try:
        from api.services import run_prediction_async
        
        print(f"开始实时预测: 店铺 {store_id}")
        
        # 直接调用预测
        evaluation = await run_prediction_async(
            shop_id=store_id,
            skip_train=skip_train
        )
        
        if not evaluation:
            raise HTTPException(
                status_code=500,
                detail=f"预测失败，请检查店铺ID {store_id} 是否正确"
            )
        
        return {
            "store_id": store_id,
            "status": "success",
            "message": "预测完成",
            "evaluation": evaluation
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"预测异常: {str(e)}"
        )
