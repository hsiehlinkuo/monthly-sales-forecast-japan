import os
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, Optional

from fastapi import HTTPException

from api.logger import log_info, log_warning
from api.mappers.task2_request_mapper import (
    build_task2_backend_payload,
    normalize_store_location,
)
from api.schemas import NewStorePredictionAPIResponse, NewStoreRequest

from .runtime import PROJECT_ROOT
from .task2_components.predict_flow import (
    generate_mock_prediction as _generate_mock_prediction_impl,
    get_candidate_stores_payload as _get_candidate_stores_payload_impl,
    get_task2_health_payload as _get_task2_health_payload_impl,
    predict_new_store_api as _predict_new_store_api_impl,
)
from .task2_components.prediction_files import (
    get_prediction_result_payload as _get_prediction_result_payload_impl,
    list_prediction_results_payload as _list_prediction_results_payload_impl,
)

if TYPE_CHECKING:
    from task2_newstore_prediction.services.prediction_service import NewStorePredictionService


TASK2_PREDICTIONS_ROOT = PROJECT_ROOT / "results" / "task2_predictions"

_prediction_service: Optional["NewStorePredictionService"] = None
_degraded_faiss_service = None
_service_error: Optional[str] = None
_service_lock = threading.Lock()
_degraded_service_lock = threading.Lock()
_warmup_lock = threading.Lock()
_warmup_state = "idle"  # idle|running|succeeded|failed
_warmup_error: Optional[str] = None
_warmup_started_at: Optional[float] = None
_warmup_finished_at: Optional[float] = None
_warmup_attempts = 0


def _ts_to_iso(ts: Optional[float]) -> Optional[str]:
    if ts is None:
        return None
    return datetime.fromtimestamp(ts).isoformat()


def get_task2_warmup_status() -> Dict:
    with _warmup_lock:
        state = _warmup_state
        error = _warmup_error
        started_at = _warmup_started_at
        finished_at = _warmup_finished_at
        attempts = _warmup_attempts
    return {
        "state": state,
        "error": error,
        "attempts": attempts,
        "started_at": _ts_to_iso(started_at),
        "finished_at": _ts_to_iso(finished_at),
        "service_initialized": _prediction_service is not None,
    }


def get_latest_prediction_metrics() -> Optional[Dict]:
    if _prediction_service is None:
        return None
    getter = getattr(_prediction_service, "get_last_prediction_metrics", None)
    if not callable(getter):
        return None
    try:
        return getter()
    except Exception as exc:
        return {"status": "unavailable", "error": str(exc)}


def get_task2_runtime_status() -> Dict:
    return {
        "service_initialized": _prediction_service is not None,
        "warmup": get_task2_warmup_status(),
        "latest_prediction_metrics": get_latest_prediction_metrics(),
    }


def _run_task2_warmup() -> None:
    global _warmup_state, _warmup_error, _warmup_started_at, _warmup_finished_at, _warmup_attempts
    with _warmup_lock:
        if _warmup_state == "running":
            return
        _warmup_state = "running"
        _warmup_error = None
        _warmup_started_at = time.time()
        _warmup_finished_at = None
        _warmup_attempts += 1
        attempt = _warmup_attempts

    log_info(f"[Task2Warmup] 启动预热 attempt={attempt}")
    try:
        get_prediction_service()
    except Exception as exc:
        with _warmup_lock:
            _warmup_state = "failed"
            _warmup_error = str(exc)
            _warmup_finished_at = time.time()
        log_warning(f"[Task2Warmup] 预热失败: {exc}")
        return

    with _warmup_lock:
        _warmup_state = "succeeded"
        _warmup_error = None
        _warmup_finished_at = time.time()
    log_info("[Task2Warmup] 预热完成")


def start_task2_warmup(force: bool = False, background: bool = True) -> bool:
    with _warmup_lock:
        current_state = _warmup_state

    if current_state == "running":
        return False
    if current_state == "succeeded" and not force:
        return False

    if background:
        thread = threading.Thread(
            target=_run_task2_warmup,
            name="task2-warmup",
            daemon=True,
        )
        thread.start()
        return True

    _run_task2_warmup()
    return True


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value:
        return value
    raise ValueError(f"{name} 环境变量未设置")


def _build_prediction_service_kwargs() -> Dict[str, str]:
    return {
        "mapbox_token": _require_env("MAPBOX_TOKEN"),
        "openai_api_key": _require_env("OPENAI_API_KEY"),
        "openai_base_url": _require_env("OPENAI_BASE_URL"),
        "openai_model": _require_env("OPENAI_MODEL"),
        "faiss_index_path": os.getenv("FAISS_INDEX_PATH", "vector_db/faiss_index.faiss"),
        "metadata_path": os.getenv("METADATA_PATH", "vector_db/store_metadata.csv"),
    }


def get_prediction_service() -> "NewStorePredictionService":
    """
    获取预测服务实例（延迟初始化）。
    """
    global _prediction_service, _service_error
    if _prediction_service is not None:
        return _prediction_service

    with _service_lock:
        if _prediction_service is not None:
            return _prediction_service

        try:
            from task2_newstore_prediction.services.prediction_service import (
                NewStorePredictionService,
            )

            if _service_error is not None:
                log_warning(f"[API] 检测到历史初始化失败，正在重试: {_service_error}")

            _prediction_service = NewStorePredictionService(**_build_prediction_service_kwargs())
            _service_error = None
            return _prediction_service
        except Exception as exc:
            _service_error = str(exc)
            raise HTTPException(status_code=503, detail=f"预测服务初始化失败: {exc}") from exc


def _get_degraded_faiss_service():
    """
    获取降级候选查询服务（metadata直读路径，惰性初始化 + 复用）。
    """
    global _degraded_faiss_service
    if _degraded_faiss_service is not None:
        return _degraded_faiss_service

    with _degraded_service_lock:
        if _degraded_faiss_service is not None:
            return _degraded_faiss_service

        from task2_newstore_prediction.services.faiss_service import FAISSVectorService

        _degraded_faiss_service = FAISSVectorService(
            index_path=os.getenv("FAISS_INDEX_PATH", "vector_db/faiss_index.faiss"),
            metadata_path=os.getenv("METADATA_PATH", "vector_db/store_metadata.csv"),
        )
        return _degraded_faiss_service


def generate_mock_prediction() -> NewStorePredictionAPIResponse:
    """
    兼容保留：生成mock预测结果。
    """
    return _generate_mock_prediction_impl()


async def predict_new_store_api(
    request: NewStoreRequest,
    get_service: Callable[[], "NewStorePredictionService"] = get_prediction_service,
) -> NewStorePredictionAPIResponse:
    """
    任务2预测入口（供router调用）。
    """
    return await _predict_new_store_api_impl(
        request=request,
        get_service=get_service,
        build_backend_payload_fn=build_task2_backend_payload,
    )


def _load_candidates_degraded(store_location: str, limit: int):
    faiss_service = _get_degraded_faiss_service()
    return faiss_service.get_candidate_stores(store_location=store_location, limit=limit)


def get_candidate_stores_payload(
    store_location: str,
    limit: int,
    get_service: Callable[[], "NewStorePredictionService"] = get_prediction_service,
    use_lightweight_probe: bool = False,
) -> Dict:
    # 轻量候选查询：服务未初始化时优先走metadata/FAISS降级路径，
    # 避免 candidate-stores 首次请求触发重型模型加载。
    if use_lightweight_probe and _prediction_service is None:
        normalized = normalize_store_location(store_location)
        try:
            candidates = _load_candidates_degraded(normalized, limit)
            return {
                "store_location": normalized,
                "requested_store_location": store_location,
                "count": len(candidates),
                "candidates": candidates,
                "degraded_mode": True,
                "service_initialized": False,
                "mode": "lightweight_probe",
                "note": "预测服务未初始化，候选店铺由轻量metadata路径提供",
            }
        except Exception:
            # 轻量路径不可用时，继续走原有逻辑（可能返回503）
            pass

    return _get_candidate_stores_payload_impl(
        store_location=store_location,
        limit=limit,
        get_service=get_service,
        normalize_store_location_fn=normalize_store_location,
        load_candidates_degraded_fn=_load_candidates_degraded,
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


def get_task2_health_payload(
    get_service: Callable[[], "NewStorePredictionService"] = get_prediction_service,
    use_lightweight_probe: bool = False,
):
    # 仅在默认健康检查入口且服务尚未初始化时，走轻量探针：
    # 避免 /health 首次访问触发重型模型加载（CLIP/FAISS）。
    if use_lightweight_probe and _prediction_service is None:
        try:
            kwargs = _build_prediction_service_kwargs()
        except Exception as exc:
            payload = {"status": "unhealthy", "error": str(exc), "service_initialized": False}
            payload.update(get_task2_runtime_status())
            return 503, payload

        faiss_path = Path(kwargs["faiss_index_path"])
        metadata_path = Path(kwargs["metadata_path"])
        missing = []
        if not faiss_path.exists():
            missing.append(str(faiss_path))
        if not metadata_path.exists():
            missing.append(str(metadata_path))

        if missing:
            payload = {
                "status": "unhealthy",
                "error": "缺少必要索引文件",
                "missing_files": missing,
                "service_initialized": False,
            }
            payload.update(get_task2_runtime_status())
            return 503, payload

        payload = {
            "status": "healthy",
            "faiss_loaded": False,
            "faiss_index_size": 0,
            "service_initialized": False,
            "mode": "lightweight_probe",
        }
        payload.update(get_task2_runtime_status())
        return 200, payload

    status_code, payload = _get_task2_health_payload_impl(get_service=get_service)
    if isinstance(payload, dict):
        payload.setdefault("service_initialized", _prediction_service is not None)
        payload.update(get_task2_runtime_status())
    return status_code, payload
