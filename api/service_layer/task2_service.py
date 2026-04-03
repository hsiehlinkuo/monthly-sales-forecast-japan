import asyncio
import os
import threading
from typing import TYPE_CHECKING, Callable, Dict, Optional

from fastapi import HTTPException

from api.logger import log_warning
from api.mappers.task2_request_mapper import build_task2_backend_payload
from api.schemas import NewStorePredictionAPIResponse, NewStoreRequest

from .runtime import PROJECT_ROOT
from .task2_components.predict_flow import predict_new_store_api as _predict_new_store_api_impl
from .task2_components.prediction_files import (
    delete_prediction_result_payload as _delete_prediction_result_payload_impl,
    get_prediction_result_payload as _get_prediction_result_payload_impl,
    list_prediction_results_payload as _list_prediction_results_payload_impl,
)

if TYPE_CHECKING:
    from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


TASK2_PREDICTIONS_ROOT = PROJECT_ROOT / "results" / "task2_predictions"

_prediction_service: Optional["NewStorePredictionService"] = None
_service_error: Optional[str] = None
_service_lock = threading.Lock()
_service_ready_event = threading.Event()
_service_init_thread: Optional[threading.Thread] = None


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value:
        return value
    raise ValueError(f"{name} 环境变量未设置")


def _build_prediction_service_kwargs() -> Dict[str, str]:
    return {
        "mapbox_token": os.getenv("MAPBOX_TOKEN", ""),
        "openai_api_key": _require_env("OPENAI_API_KEY"),
        "openai_base_url": _require_env("OPENAI_BASE_URL"),
        "openai_model": _require_env("OPENAI_MODEL"),
        "metadata_path": os.getenv("METADATA_PATH", "vector_db/store_metadata.csv"),
        "source_csv_path": os.getenv("TASK2_RF_SOURCE_CSV", ""),
        "image_dir": os.getenv("TASK2_RF_IMAGE_DIR", ""),
    }


def get_prediction_service() -> "NewStorePredictionService":
    """
    获取预测服务实例（延迟初始化）。
    """
    global _prediction_service, _service_error
    if _prediction_service is not None:
        _service_ready_event.set()
        return _prediction_service

    with _service_lock:
        if _prediction_service is not None:
            _service_ready_event.set()
            return _prediction_service

        try:
            from task2_newstore_prediction.services.prediction_service import (
                NewStorePredictionService,
            )

            if _service_error is not None:
                log_warning(f"[API] 检测到历史初始化失败，正在重试: {_service_error}")

            _prediction_service = NewStorePredictionService(**_build_prediction_service_kwargs())
            _service_error = None
            _service_ready_event.set()
            return _prediction_service
        except Exception as exc:
            _service_error = str(exc)
            _service_ready_event.clear()
            raise HTTPException(status_code=503, detail=f"预测服务初始化失败: {exc}") from exc


def _spawn_service_init_thread_if_needed() -> bool:
    """
    启动后台初始化线程（若尚未就绪且未在初始化中）。
    """
    global _service_init_thread
    if _prediction_service is not None:
        _service_ready_event.set()
        return False

    with _service_lock:
        if _prediction_service is not None:
            _service_ready_event.set()
            return False
        if _service_init_thread is not None and _service_init_thread.is_alive():
            return False

        def _worker():
            try:
                get_prediction_service()
            except Exception as exc:
                log_warning(f"[Task2Init] 后台初始化失败: {exc}")

        _service_init_thread = threading.Thread(
            target=_worker,
            name="task2-service-init",
            daemon=True,
        )
        _service_init_thread.start()
        return True


async def get_prediction_service_with_timeout(timeout_sec: float) -> "NewStorePredictionService":
    """
    限时等待预测服务就绪。冷启动时只启动一个后台初始化线程，避免并发请求重复触发重任务。
    """
    if _prediction_service is not None:
        return _prediction_service

    _spawn_service_init_thread_if_needed()
    timeout = max(0.0, float(timeout_sec))
    ready = await asyncio.to_thread(_service_ready_event.wait, timeout)
    if ready and _prediction_service is not None:
        return _prediction_service
    raise HTTPException(status_code=503, detail=f"预测服务初始化中（已等待 {timeout:.2f}s）")


async def predict_new_store_api(
    request: NewStoreRequest,
    get_service: Callable[[], "NewStorePredictionService"] = get_prediction_service,
) -> NewStorePredictionAPIResponse:
    """
    任务2预测入口（供router调用）。
    """
    get_service_with_timeout_fn = (
        get_prediction_service_with_timeout
        if get_service is get_prediction_service
        else None
    )
    return await _predict_new_store_api_impl(
        request=request,
        get_service=get_service,
        build_backend_payload_fn=build_task2_backend_payload,
        get_service_with_timeout_fn=get_service_with_timeout_fn,
    )


def get_prediction_result_payload(store_id: str) -> Dict:
    return _get_prediction_result_payload_impl(
        store_id=store_id,
        predictions_root=TASK2_PREDICTIONS_ROOT,
    )


def list_prediction_results_payload(limit: int, offset: int) -> Dict:
    return _list_prediction_results_payload_impl(
        limit=limit,
        offset=offset,
        predictions_root=TASK2_PREDICTIONS_ROOT,
    )


def delete_prediction_result_payload(store_id: str) -> Dict:
    return _delete_prediction_result_payload_impl(
        store_id=store_id,
        predictions_root=TASK2_PREDICTIONS_ROOT,
    )
