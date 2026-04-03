import json
import math
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import BackgroundTasks, HTTPException

from .runtime import PREDICTIONS_ROOT, RESULTS_ROOT, generating_lock, generating_reports
from .store_service import get_all_stores, get_store_by_id, search_stores
from .task1_service import (
    TASK1_AVAILABLE,
    check_has_reflections,
    generate_prediction_report_async,
    get_batch_predictions,
    get_prediction_report,
)
from task1_monthly_prediction.utils.input_selection import normalize_input_code, selection_cache_key

TASK1_RUNS_ROOT = RESULTS_ROOT / "runs"
STALE_RUN_TIMEOUT = timedelta(minutes=30)


def _build_generating_placeholder_report(
    store_id: str,
    message: str,
    *,
    has_reflections: Optional[bool] = None,
    estimated_time: Optional[str] = None,
) -> Dict[str, Any]:
    store = get_store_by_id(store_id) or {}
    if isinstance(store, dict):
        store_name = store.get("storeName", store_id)
    else:
        store_name = getattr(store, "storeName", store_id)
    now = datetime.now()
    return {
        "storeId": store_id,
        "storeName": store_name,
        "errorMetrics": {
            "mae": 0.0,
            "mape": 0.0,
            "wmape": 0.0,
        },
        "monthlyData": [],
        "generatedAt": now.isoformat(),
        "status": "generating",
        "message": message,
        "isPlaceholder": True,
        "hasReflections": has_reflections,
        "estimatedTime": estimated_time,
    }


def list_stores_payload():
    return get_all_stores()


def search_stores_payload(q: str):
    return search_stores(q)


def get_store_payload(store_id: str):
    store = get_store_by_id(store_id)
    if not store:
        raise HTTPException(status_code=404, detail=f"店铺 {store_id} 不存在")
    return store


def _resolve_cache_key(store_id: str, input_code: str | None) -> str:
    return selection_cache_key(store_id, input_code)


def _normalize_input_code_or_400(input_code: str | None) -> str | None:
    try:
        return normalize_input_code(input_code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _report_exists(store_id: str, input_code: str | None = None) -> bool:
    cache_key = _resolve_cache_key(store_id, input_code)
    for key in (cache_key, store_id):
        evaluation_path = PREDICTIONS_ROOT / f"{key}_evaluation.json"
        annual_report_path = PREDICTIONS_ROOT / f"{key}_annual_report.json"
        if evaluation_path.exists() or annual_report_path.exists():
            return True
    return False


def _require_run_dir(run_id: str) -> Path:
    run_dir = TASK1_RUNS_ROOT / run_id
    if not run_dir.exists() or not run_dir.is_dir():
        raise HTTPException(status_code=404, detail=f"run_id 不存在: {run_id}")
    return run_dir


def _read_json_file(path: Path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取文件失败: {path.name} ({exc})") from exc


def _read_jsonl_file(path: Path) -> List[dict]:
    events = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                row = line.strip()
                if not row:
                    continue
                try:
                    events.append(json.loads(row))
                except json.JSONDecodeError:
                    continue
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取事件文件失败: {path.name} ({exc})") from exc
    return events


def _parse_iso_datetime(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def _sanitize_path_string(value: str) -> str:
    if not value.startswith("/"):
        return value

    normalized = value.replace("\\", "/")
    for marker in ("/results/", "/data/", "/images/"):
        idx = normalized.find(marker)
        if idx >= 0:
            return normalized[idx + 1 :]

    return Path(normalized).name


def _sanitize_payload_paths(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _sanitize_payload_paths(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_payload_paths(item) for item in value]
    if isinstance(value, str):
        return _sanitize_path_string(value)
    return value


def _mark_stale_running_stages(progress: dict) -> dict:
    if not isinstance(progress, dict):
        return progress

    updated_at = _parse_iso_datetime(progress.get("updated_at"))
    if not updated_at or datetime.now() - updated_at <= STALE_RUN_TIMEOUT:
        return progress

    stages = progress.get("stages", {})
    if not isinstance(stages, dict):
        return progress

    running_stages = [
        stage for stage, item in stages.items() if isinstance(item, dict) and item.get("status") == "running"
    ]
    if not running_stages:
        return progress

    stale_progress = deepcopy(progress)
    stale_stages = stale_progress.setdefault("stages", {})
    for stage in running_stages:
        payload = stale_stages.get(stage)
        if not isinstance(payload, dict):
            continue
        payload["status"] = "failed"
        payload["error"] = payload.get("error") or "run stale: exceeded 30 minutes without updates"
    return stale_progress


def _summarize_run_status(progress: dict) -> str:
    stages = progress.get("stages", {}) if isinstance(progress, dict) else {}
    statuses = {str(item.get("status")) for item in stages.values() if isinstance(item, dict)}
    if "failed" in statuses:
        return "failed"
    if stages and all(
        isinstance(item, dict) and item.get("status") == "completed"
        for item in stages.values()
    ):
        return "completed"
    if "running" in statuses or statuses:
        return "running"
    return "unknown"


def _safe_float(value) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _collect_run_snapshots(
    *,
    shop_id: str | None = None,
    scan_limit: int | None = None,
) -> List[Dict[str, Any]]:
    if not TASK1_RUNS_ROOT.exists():
        return []

    run_dirs = sorted(
        [p for p in TASK1_RUNS_ROOT.iterdir() if p.is_dir()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if scan_limit is not None:
        run_dirs = run_dirs[:scan_limit]

    snapshots = []
    for run_dir in run_dirs:
        manifest_path = run_dir / "manifest.json"
        progress_path = run_dir / "progress.json"
        manifest = _read_json_file(manifest_path) if manifest_path.exists() else {}
        progress = _read_json_file(progress_path) if progress_path.exists() else {}
        progress = _mark_stale_running_stages(progress)
        run_shop_id = manifest.get("shop_id")
        if shop_id and str(run_shop_id or "") != str(shop_id):
            continue
        stages = progress.get("stages", {}) if isinstance(progress, dict) else {}
        snapshots.append(
            {
                "run_id": manifest.get("run_id") or run_dir.name,
                "created_at": manifest.get("created_at"),
                "updated_at": progress.get("updated_at"),
                "shop_id": run_shop_id,
                "shop_name": manifest.get("shop_name"),
                "mode": manifest.get("mode"),
                "status": _summarize_run_status(progress),
                "stage_count": len(stages),
                "completed_stage_count": len(
                    [
                        1
                        for item in stages.values()
                        if isinstance(item, dict) and item.get("status") == "completed"
                    ]
                ),
                "manifest": manifest,
                "progress": progress,
            }
        )
    return snapshots


def _estimate_generation_time(has_reflections: bool) -> str:
    return "5-10分钟" if has_reflections else "10-15分钟"


def _start_background_generation(
    store_id: str,
    background_tasks: BackgroundTasks,
    *,
    input_code: str | None = None,
    skip_train: Optional[bool] = None,
):
    cache_key = _resolve_cache_key(store_id, input_code)

    async def generate_task():
        try:
            await generate_prediction_report_async(
                store_id,
                skip_train=skip_train,
                cache_key=cache_key,
                input_code=input_code,
            )
        finally:
            with generating_lock:
                generating_reports.pop(cache_key, None)

    background_tasks.add_task(generate_task)


def get_prediction_or_start_payload(
    store_id: str,
    background_tasks: BackgroundTasks,
    input_code: str | None = None,
):
    input_code = _normalize_input_code_or_400(input_code)
    cache_key = _resolve_cache_key(store_id, input_code)
    report = get_prediction_report(store_id, cache_key=cache_key)
    if report:
        return report

    with generating_lock:
        if cache_key in generating_reports:
            start_time = generating_reports[cache_key]
            elapsed = (datetime.now() - start_time).total_seconds()
            has_reflections = check_has_reflections(store_id)
            message = f"预测报告正在生成中（已耗时 {int(elapsed)} 秒）"
            return _build_generating_placeholder_report(
                store_id,
                message,
                has_reflections=has_reflections,
                estimated_time=_estimate_generation_time(has_reflections),
            )
        generating_reports[cache_key] = datetime.now()

    has_reflections = check_has_reflections(store_id)
    if input_code is None:
        _start_background_generation(
            store_id,
            background_tasks,
            skip_train=has_reflections,
        )
    else:
        _start_background_generation(
            store_id,
            background_tasks,
            input_code=input_code,
            skip_train=has_reflections,
        )
    return _build_generating_placeholder_report(
        store_id,
        "预测报告不存在，已启动后台生成",
        has_reflections=has_reflections,
        estimated_time=_estimate_generation_time(has_reflections),
    )


def batch_prediction_payload(store_ids: List[str], background_tasks: BackgroundTasks):
    if not store_ids:
        raise HTTPException(status_code=400, detail="storeIds 不能为空")
    reports = get_batch_predictions(store_ids)
    existing_ids = {
        report.get("storeId")
        for report in reports
        if isinstance(report, dict) and report.get("storeId")
    }
    for store_id in store_ids:
        if store_id in existing_ids:
            continue
        reports.append(get_prediction_or_start_payload(store_id, background_tasks))
    return reports


def schedule_prediction_generation(
    store_id: str,
    background_tasks: BackgroundTasks,
    input_code: str | None = None,
):
    input_code = _normalize_input_code_or_400(input_code)
    cache_key = _resolve_cache_key(store_id, input_code)
    if _report_exists(store_id, input_code):
        return {
            "message": "预测报告已存在",
            "store_id": store_id,
            "status": "exists",
        }

    with generating_lock:
        if cache_key in generating_reports:
            start_time = generating_reports[cache_key]
            elapsed = (datetime.now() - start_time).total_seconds()
            has_reflections = check_has_reflections(store_id)
            return {
                "message": "预测报告已在后台生成中",
                "store_id": store_id,
                "status": "generating",
                "elapsed_seconds": int(elapsed),
                "has_reflections": has_reflections,
                "estimated_time": _estimate_generation_time(has_reflections),
            }
        generating_reports[cache_key] = datetime.now()

    has_reflections = check_has_reflections(store_id)
    if input_code is None:
        _start_background_generation(
            store_id,
            background_tasks,
            skip_train=has_reflections,
        )
    else:
        _start_background_generation(
            store_id,
            background_tasks,
            input_code=input_code,
            skip_train=has_reflections,
        )
    return {
        "message": "预测报告生成任务已启动，请稍后查询结果",
        "store_id": store_id,
        "status": "generating",
        "has_reflections": has_reflections,
        "estimated_time": _estimate_generation_time(has_reflections),
    }


def get_prediction_status_payload(store_id: str, input_code: str | None = None):
    input_code = _normalize_input_code_or_400(input_code)
    cache_key = _resolve_cache_key(store_id, input_code)
    if _report_exists(store_id, input_code):
        return {
            "store_id": store_id,
            "status": "exists",
            "message": "预测报告已存在",
        }

    with generating_lock:
        if cache_key in generating_reports:
            start_time = generating_reports[cache_key]
            elapsed = (datetime.now() - start_time).total_seconds()
            has_reflections = check_has_reflections(store_id)
            return {
                "store_id": store_id,
                "status": "generating",
                "message": "预测报告正在生成中",
                "elapsed_seconds": int(elapsed),
                "has_reflections": has_reflections,
                "estimated_time": _estimate_generation_time(has_reflections),
            }

    return {
        "store_id": store_id,
        "status": "not_found",
        "message": "预测报告不存在",
    }


def get_prediction_process_payload(
    store_id: str,
    background_tasks: BackgroundTasks,
    *,
    input_code: str | None = None,
    auto_start: bool = True,
    events_limit: int = 200,
    events_offset: int = 0,
):
    input_code = _normalize_input_code_or_400(input_code)
    if events_limit < 1:
        raise HTTPException(status_code=400, detail="events_limit 必须 >= 1")
    if events_offset < 0:
        raise HTTPException(status_code=400, detail="events_offset 必须 >= 0")

    report = None
    if auto_start:
        report = get_prediction_or_start_payload(store_id, background_tasks, input_code=input_code)
    else:
        report = get_prediction_report(store_id, cache_key=_resolve_cache_key(store_id, input_code))

    lifecycle = get_prediction_status_payload(store_id, input_code=input_code)
    if report is None and lifecycle.get("status") == "exists":
        report = get_prediction_report(store_id, cache_key=_resolve_cache_key(store_id, input_code))

    latest_run = None
    progress = None
    events = None
    checkpoints = None

    runs_payload = list_task1_runs_payload(limit=1, offset=0, shop_id=store_id)
    runs = runs_payload.get("runs", [])
    if runs:
        row = runs[0]
        run_id = row.get("run_id")
        if run_id:
            latest_run = {
                "run_id": run_id,
                "status": row.get("status", "unknown"),
                "created_at": row.get("created_at"),
                "updated_at": row.get("updated_at"),
                "mode": row.get("mode"),
            }
            try:
                progress = get_task1_run_progress_payload(run_id)
            except HTTPException as exc:
                if exc.status_code != 404:
                    raise
            events = list_task1_run_events_payload(
                run_id=run_id,
                limit=events_limit,
                offset=events_offset,
            )
            checkpoints = list_task1_run_checkpoints_payload(run_id)

    lifecycle_status = str(lifecycle.get("status", "unknown"))
    poll_after_seconds = 3 if lifecycle_status == "generating" else 30

    return {
        "store_id": store_id,
        "lifecycle": lifecycle,
        "report": report,
        "latest_run": latest_run,
        "progress": progress,
        "events": events,
        "checkpoints": checkpoints,
        "poll_after_seconds": poll_after_seconds,
    }


def list_task1_runs_payload(limit: int = 20, offset: int = 0, shop_id: str | None = None):
    if limit < 1:
        raise HTTPException(status_code=400, detail="limit 必须 >= 1")
    if offset < 0:
        raise HTTPException(status_code=400, detail="offset 必须 >= 0")

    snapshots = _collect_run_snapshots(shop_id=shop_id)
    rows = [
        {
            "run_id": item["run_id"],
            "created_at": item["created_at"],
            "updated_at": item["updated_at"],
            "shop_id": item["shop_id"],
            "shop_name": item["shop_name"],
            "mode": item["mode"],
            "status": item["status"],
            "stage_count": item["stage_count"],
            "completed_stage_count": item["completed_stage_count"],
        }
        for item in snapshots
    ]

    total = len(rows)
    paged = rows[offset : offset + limit]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "runs": paged,
    }


def _summarize_failed_stage(progress: dict) -> Dict[str, Optional[str]]:
    stages = progress.get("stages", {}) if isinstance(progress, dict) else {}
    failed = [
        (stage, item)
        for stage, item in stages.items()
        if isinstance(item, dict) and item.get("status") == "failed"
    ]
    if not failed:
        return {"failed_stage": None, "failed_error": None, "failed_at": None}

    failed.sort(key=lambda x: str(x[1].get("updated_at") or ""), reverse=True)
    stage, payload = failed[0]
    return {
        "failed_stage": stage,
        "failed_error": payload.get("error"),
        "failed_at": payload.get("updated_at"),
    }


def _build_stage_duration_metrics(snapshots: List[Dict[str, Any]]) -> Dict[str, Dict[str, float | int]]:
    stage_values: Dict[str, List[float]] = {}
    for snap in snapshots:
        progress = snap.get("progress", {})
        stages = progress.get("stages", {}) if isinstance(progress, dict) else {}
        for stage, payload in stages.items():
            if not isinstance(payload, dict):
                continue
            dur = _safe_float(payload.get("duration_sec"))
            if dur is None:
                continue
            stage_values.setdefault(stage, []).append(dur)

    metrics: Dict[str, Dict[str, float | int]] = {}
    for stage, values in stage_values.items():
        if not values:
            continue
        ordered = sorted(values)
        count = len(ordered)
        p95_idx = max(0, min(count - 1, math.ceil(count * 0.95) - 1))
        metrics[stage] = {
            "samples": count,
            "avg_sec": round(sum(ordered) / count, 4),
            "p95_sec": round(ordered[p95_idx], 4),
            "max_sec": round(ordered[-1], 4),
        }
    return metrics


def get_task1_runs_overview_payload(scan_limit: int = 100, shop_id: str | None = None):
    if scan_limit < 1:
        raise HTTPException(status_code=400, detail="scan_limit 必须 >= 1")

    snapshots = _collect_run_snapshots(shop_id=shop_id, scan_limit=scan_limit)
    status_counts = {"completed": 0, "running": 0, "failed": 0, "unknown": 0}
    for snap in snapshots:
        status = snap.get("status") or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1

    latest_run = None
    if snapshots:
        first = snapshots[0]
        latest_run = {
            "run_id": first["run_id"],
            "created_at": first["created_at"],
            "updated_at": first["updated_at"],
            "shop_id": first["shop_id"],
            "shop_name": first["shop_name"],
            "mode": first["mode"],
            "status": first["status"],
            "stage_count": first["stage_count"],
            "completed_stage_count": first["completed_stage_count"],
        }

    latest_failed_run = None
    for snap in snapshots:
        failed = _summarize_failed_stage(snap.get("progress", {}))
        if failed["failed_stage"] is None:
            continue
        latest_failed_run = {
            "run_id": snap["run_id"],
            "shop_id": snap["shop_id"],
            "shop_name": snap["shop_name"],
            "status": snap["status"],
            **failed,
        }
        break

    with generating_lock:
        active_prediction_jobs = [
            {
                "store_id": store_id,
                "elapsed_seconds": int((datetime.now() - started_at).total_seconds()),
            }
            for store_id, started_at in generating_reports.items()
        ]

    return {
        "scan_limit": scan_limit,
        "shop_id_filter": shop_id,
        "total_runs": len(snapshots),
        "status_counts": status_counts,
        "latest_run": latest_run,
        "latest_failed_run": latest_failed_run,
        "key_stage_metrics": _build_stage_duration_metrics(snapshots),
        "active_prediction_jobs": active_prediction_jobs,
    }


def _calc_total_duration_sec(progress: dict) -> Optional[float]:
    stages = progress.get("stages", {}) if isinstance(progress, dict) else {}
    values = []
    for payload in stages.values():
        if not isinstance(payload, dict):
            continue
        dur = _safe_float(payload.get("duration_sec"))
        if dur is None:
            continue
        values.append(dur)
    if not values:
        return None
    return round(sum(values), 4)


def get_task1_runs_dashboard_payload(
    scan_limit: int = 200,
    recent_limit: int = 20,
    shop_id: str | None = None,
):
    if scan_limit < 1:
        raise HTTPException(status_code=400, detail="scan_limit 必须 >= 1")
    if recent_limit < 1:
        raise HTTPException(status_code=400, detail="recent_limit 必须 >= 1")

    snapshots = _collect_run_snapshots(shop_id=shop_id, scan_limit=scan_limit)
    overview = get_task1_runs_overview_payload(scan_limit=scan_limit, shop_id=shop_id)

    timeline = []
    for snap in snapshots[:recent_limit]:
        failed = _summarize_failed_stage(snap.get("progress", {}))
        timeline.append(
            {
                "run_id": snap["run_id"],
                "created_at": snap["created_at"],
                "updated_at": snap["updated_at"],
                "shop_id": snap["shop_id"],
                "shop_name": snap["shop_name"],
                "mode": snap["mode"],
                "status": snap["status"],
                "stage_count": snap["stage_count"],
                "completed_stage_count": snap["completed_stage_count"],
                "failed_stage": failed["failed_stage"],
                "failed_error": failed["failed_error"],
                "total_duration_sec": _calc_total_duration_sec(snap.get("progress", {})),
            }
        )

    failure_summary = []
    for snap in snapshots:
        failed = _summarize_failed_stage(snap.get("progress", {}))
        if not failed["failed_stage"]:
            continue
        failure_summary.append(
            {
                "run_id": snap["run_id"],
                "shop_id": snap["shop_id"],
                "shop_name": snap["shop_name"],
                "failed_stage": failed["failed_stage"],
                "failed_error": failed["failed_error"],
                "failed_at": failed["failed_at"],
                "updated_at": snap["updated_at"],
            }
        )
        if len(failure_summary) >= recent_limit:
            break

    return {
        "scan_limit": scan_limit,
        "recent_limit": recent_limit,
        "shop_id_filter": shop_id,
        "overview": overview,
        "timeline": timeline,
        "failure_summary": failure_summary,
    }


def get_task1_run_manifest_payload(run_id: str):
    run_dir = _require_run_dir(run_id)
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        raise HTTPException(status_code=404, detail=f"manifest 不存在: {run_id}")
    return _sanitize_payload_paths(_read_json_file(manifest_path))


def get_task1_run_progress_payload(run_id: str):
    run_dir = _require_run_dir(run_id)
    progress_path = run_dir / "progress.json"
    if not progress_path.exists():
        raise HTTPException(status_code=404, detail=f"progress 不存在: {run_id}")
    progress = _read_json_file(progress_path)
    progress = _mark_stale_running_stages(progress)
    return _sanitize_payload_paths(progress)


def list_task1_run_events_payload(run_id: str, limit: int = 200, offset: int = 0):
    if limit < 1:
        raise HTTPException(status_code=400, detail="limit 必须 >= 1")
    if offset < 0:
        raise HTTPException(status_code=400, detail="offset 必须 >= 0")

    run_dir = _require_run_dir(run_id)
    events_path = run_dir / "events.jsonl"
    if not events_path.exists():
        return {"run_id": run_id, "total": 0, "limit": limit, "offset": offset, "events": []}

    events = _sanitize_payload_paths(_read_jsonl_file(events_path))
    total = len(events)
    paged = events[offset : offset + limit]
    return {
        "run_id": run_id,
        "total": total,
        "limit": limit,
        "offset": offset,
        "events": paged,
    }


def list_task1_run_checkpoints_payload(run_id: str):
    run_dir = _require_run_dir(run_id)
    ckpt_dir = run_dir / "checkpoints"
    if not ckpt_dir.exists():
        return {"run_id": run_id, "count": 0, "checkpoints": []}

    checkpoints = []
    for path in sorted(ckpt_dir.glob("*.json"), key=lambda p: p.stat().st_mtime):
        stat = path.stat()
        checkpoints.append(
            {
                "stage": path.stem,
                "file": path.name,
                "size_bytes": stat.st_size,
                "updated_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            }
        )
    return {
        "run_id": run_id,
        "count": len(checkpoints),
        "checkpoints": checkpoints,
    }


def get_task1_run_checkpoint_payload(run_id: str, stage: str):
    run_dir = _require_run_dir(run_id)
    ckpt_path = run_dir / "checkpoints" / f"{stage}.json"
    if not ckpt_path.exists():
        raise HTTPException(status_code=404, detail=f"checkpoint 不存在: {run_id}/{stage}")
    return _sanitize_payload_paths(_read_json_file(ckpt_path))


def _load_existing_prediction_artifact(
    store_id: str,
    input_code: str | None = None,
) -> Optional[Dict[str, Any]]:
    cache_key = _resolve_cache_key(store_id, input_code)
    for key in (cache_key, store_id):
        evaluation_path = PREDICTIONS_ROOT / f"{key}_evaluation.json"
        annual_report_path = PREDICTIONS_ROOT / f"{key}_annual_report.json"
        for path in (evaluation_path, annual_report_path):
            if path.exists():
                return _sanitize_payload_paths(_read_json_file(path))
    return None


async def predict_now_payload(
    store_id: str,
    skip_train: bool = True,
    input_code: str | None = None,
    background_tasks: BackgroundTasks | None = None,
):
    input_code = _normalize_input_code_or_400(input_code)
    cache_key = _resolve_cache_key(store_id, input_code)
    if not TASK1_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="任务1模块不可用，请使用 /prediction/{store_id}/generate 接口",
        )

    evaluation = _load_existing_prediction_artifact(store_id, input_code=input_code)
    if evaluation:
        return {
            "store_id": store_id,
            "status": "success",
            "message": "已返回现有预测结果",
            "evaluation": evaluation,
        }

    with generating_lock:
        if cache_key in generating_reports:
            elapsed = int((datetime.now() - generating_reports[cache_key]).total_seconds())
            return {
                "store_id": store_id,
                "status": "generating",
                "message": f"预测任务正在后台执行中（已耗时 {elapsed} 秒），请改用 /prediction/{{store_id}}/status 或 /process 查询",
                "evaluation": None,
            }
        generating_reports[cache_key] = datetime.now()

    if background_tasks is None:
        with generating_lock:
            generating_reports.pop(cache_key, None)
        raise HTTPException(status_code=500, detail="predict-now 缺少后台任务上下文")

    if input_code is None:
        _start_background_generation(
            store_id,
            background_tasks,
            skip_train=skip_train,
        )
    else:
        _start_background_generation(
            store_id,
            background_tasks,
            input_code=input_code,
            skip_train=skip_train,
        )
    return {
        "store_id": store_id,
        "status": "generating",
        "message": "预测已转为后台执行，请使用 /prediction/{store_id}/status 或 /process 查询结果",
        "evaluation": None,
    }
