# -*- coding: utf-8 -*-
"""
API适配器 - 将LangGraph工作流包装为API可调用的函数

这个模块提供了一个简化的接口,让FastAPI可以直接调用任务1的预测功能,
而不需要通过subprocess调用外部脚本。
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, Optional

try:
    from state import create_initial_state
    from graph import create_app
    from parallel_training import run_parallel_prediction_workflow
except ModuleNotFoundError:
    from task1_monthly_prediction.state import create_initial_state
    from task1_monthly_prediction.graph import create_app
    from task1_monthly_prediction.parallel_training import run_parallel_prediction_workflow


# 创建线程池用于异步执行
_executor = ThreadPoolExecutor(max_workers=4)


class PredictionWorkflowError(RuntimeError):
    """工作流执行失败时抛出的结构化异常。"""

    def __init__(self, message: str, *, run_id: str | None = None):
        super().__init__(message)
        self.run_id = run_id


def run_prediction_sync(
    shop_name: str = None,
    shop_id: str = None,
    train_months: list = None,
    predict_months: list = None,
    skip_train: bool = False,
    input_code: str = None,
    use_parallel: bool = True,
    workers: int = 4,
    resume_run_id: str = None,
) -> Optional[Dict]:
    """
    同步执行预测工作流
    
    Args:
        shop_name: 店铺名称
        shop_id: 店铺ID
        train_months: 训练月份列表
        predict_months: 预测月份列表
        skip_train: 是否跳过训练
        use_parallel: 是否启用并行执行器
        workers: 并行执行最大线程数
        resume_run_id: 从历史run_id断点续跑（仅并行模式生效）
    
    Returns:
        评估结果字典,失败返回None
    """
    try:
        if use_parallel:
            final_state = run_parallel_prediction_workflow(
                shop_name=shop_name,
                shop_id=shop_id,
                train_months=train_months,
                predict_months=predict_months,
                skip_train=skip_train,
                input_code=input_code,
                max_workers=workers,
                resume_run_id=resume_run_id,
            )
        else:
            # 创建初始状态
            initial_state = create_initial_state(
                shop_name=shop_name,
                shop_id=shop_id,
                input_code=input_code,
            )

            # 更新月份配置
            if skip_train:
                initial_state["train_months"] = []
            elif train_months:
                initial_state["train_months"] = train_months

            if predict_months:
                initial_state["predict_months"] = predict_months

            if input_code is not None:
                initial_state["input_code"] = input_code

            # 创建并运行工作流
            app = create_app()

            # 执行图
            final_state = app.invoke(
                initial_state,
                config={"recursion_limit": 300}
            )
        
        # 检查错误
        if final_state.get("error"):
            message = str(final_state["error"])
            print(f"预测错误: {message}")
            raise PredictionWorkflowError(message, run_id=final_state.get("run_id"))
        
        evaluation = final_state.get("evaluation")
        if evaluation is not None:
            evaluation["run_id"] = final_state.get("run_id")
        return evaluation
        
    except PredictionWorkflowError:
        raise
    except Exception as e:
        print(f"预测异常: {e}")
        import traceback
        traceback.print_exc()
        raise PredictionWorkflowError(str(e))


async def run_prediction_async(
    shop_name: str = None,
    shop_id: str = None,
    train_months: list = None,
    predict_months: list = None,
    skip_train: bool = False,
    input_code: str = None,
    use_parallel: bool = True,
    workers: int = 4,
    resume_run_id: str = None,
) -> Optional[Dict]:
    """
    异步执行预测工作流
    
    在线程池中运行同步的预测函数,避免阻塞事件循环
    
    Args:
        shop_name: 店铺名称
        shop_id: 店铺ID
        train_months: 训练月份列表
        predict_months: 预测月份列表
        skip_train: 是否跳过训练
        use_parallel: 是否启用并行执行器
        workers: 并行执行最大线程数
        resume_run_id: 从历史run_id断点续跑（仅并行模式生效）
    
    Returns:
        评估结果字典,失败返回None
    """
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        _executor,
        run_prediction_sync,
        shop_name,
        shop_id,
        train_months,
        predict_months,
        skip_train,
        input_code,
        use_parallel,
        workers,
        resume_run_id,
    )


def quick_predict(
    shop_id: str,
    skip_train: bool = True,
    input_code: str = None,
    use_parallel: bool = True,
    workers: int = 4,
) -> Optional[Dict]:
    """
    快速预测 - 使用默认配置
    
    Args:
        shop_id: 店铺ID
        skip_train: 是否跳过训练(默认True,使用已有反思记录)
        use_parallel: 是否启用并行执行器
        workers: 并行执行最大线程数
    
    Returns:
        评估结果字典
    """
    return run_prediction_sync(
        shop_id=shop_id,
        skip_train=skip_train,
        input_code=input_code,
        use_parallel=use_parallel,
        workers=workers,
    )


async def quick_predict_async(
    shop_id: str,
    skip_train: bool = True,
    input_code: str = None,
    use_parallel: bool = True,
    workers: int = 4,
) -> Optional[Dict]:
    """
    快速预测(异步) - 使用默认配置
    
    Args:
        shop_id: 店铺ID
        skip_train: 是否跳过训练(默认True,使用已有反思记录)
        use_parallel: 是否启用并行执行器
        workers: 并行执行最大线程数
    
    Returns:
        评估结果字典
    """
    return await run_prediction_async(
        shop_id=shop_id,
        skip_train=skip_train,
        input_code=input_code,
        use_parallel=use_parallel,
        workers=workers,
    )
