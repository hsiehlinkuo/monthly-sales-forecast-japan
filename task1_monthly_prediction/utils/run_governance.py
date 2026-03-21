# -*- coding: utf-8 -*-
"""
任务1运行治理与可观测工具
"""
from __future__ import annotations

import json
import subprocess
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from config import PROJECT_ROOT, RESULTS_DIR, LLM_MODEL, LLM_TEMPERATURE, LLM_BASE_URL
except ModuleNotFoundError:
    from task1_monthly_prediction.config import (
        PROJECT_ROOT,
        RESULTS_DIR,
        LLM_MODEL,
        LLM_TEMPERATURE,
        LLM_BASE_URL,
    )


RUNS_DIR = RESULTS_DIR / "runs"
RUNS_DIR.mkdir(parents=True, exist_ok=True)

_ACTIVE_LOCK = threading.Lock()
_ACTIVE_EVENTS_PATH: Optional[Path] = None


def _now_iso() -> str:
    return datetime.now().isoformat()


def _safe_json_dump(path: Path, data: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def _append_jsonl(path: Path, row: Dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def _compact_state_for_checkpoint(state: Dict) -> Dict:
    """
    压缩checkpoint体积：
    - 卫星图base64体积很大，保存checkpoint时剔除并记录长度元信息。
    - 运行恢复时由并行执行器按shop重新加载卫星图，避免丢失视觉能力。
    """
    compact = dict(state)
    satellite_base64 = compact.get("satellite_image_base64")
    if isinstance(satellite_base64, str) and satellite_base64:
        compact["satellite_image_base64"] = None
        compact["_satellite_image_base64_omitted"] = True
        compact["_satellite_image_base64_len"] = len(satellite_base64)
    return compact


def _git_snapshot() -> Dict:
    def _run_git(*args: str) -> Optional[str]:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=str(PROJECT_ROOT),
                text=True,
                capture_output=True,
                check=False,
            )
        except Exception:
            return None
        if result.returncode != 0:
            return None
        return result.stdout.strip()

    commit = _run_git("rev-parse", "HEAD")
    short = _run_git("rev-parse", "--short", "HEAD")
    status = _run_git("status", "--porcelain")
    dirty = None if status is None else bool(status)
    return {"commit": commit, "short": short, "dirty": dirty}


def emit_active_event(event_type: str, **fields) -> None:
    """供全局模块（如LLM客户端）写入当前run的结构化事件。"""
    with _ACTIVE_LOCK:
        path = _ACTIVE_EVENTS_PATH
    if not path:
        return
    row = {
        "ts": _now_iso(),
        "run_id": path.parent.name,
        "event": event_type,
    }
    row.update(fields)
    _append_jsonl(path, row)


@dataclass
class RunGovernance:
    run_id: str
    run_dir: Path
    events_path: Path
    manifest_path: Path
    progress_path: Path
    checkpoints_dir: Path
    progress: Dict = field(default_factory=dict)

    @classmethod
    def create_new(
        cls,
        shop_name: Optional[str],
        shop_id: Optional[str],
        mode: str,
        params: Dict,
    ) -> "RunGovernance":
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_id = f"task1_{stamp}_{uuid.uuid4().hex[:8]}"
        run_dir = RUNS_DIR / run_id
        gov = cls(
            run_id=run_id,
            run_dir=run_dir,
            events_path=run_dir / "events.jsonl",
            manifest_path=run_dir / "manifest.json",
            progress_path=run_dir / "progress.json",
            checkpoints_dir=run_dir / "checkpoints",
        )
        manifest = {
            "run_id": run_id,
            "created_at": _now_iso(),
            "shop_name": shop_name,
            "shop_id": shop_id,
            "mode": mode,
            "params": params,
            "llm": {
                "model": LLM_MODEL,
                "temperature": LLM_TEMPERATURE,
                "base_url": LLM_BASE_URL,
            },
            "code": _git_snapshot(),
        }
        _safe_json_dump(gov.manifest_path, manifest)
        gov.progress = {"run_id": run_id, "updated_at": _now_iso(), "stages": {}}
        _safe_json_dump(gov.progress_path, gov.progress)
        gov.emit("run_started", mode=mode)
        return gov

    @classmethod
    def attach_existing(cls, run_id: str) -> "RunGovernance":
        run_dir = RUNS_DIR / run_id
        if not run_dir.exists():
            raise FileNotFoundError(f"找不到运行ID: {run_id}")
        gov = cls(
            run_id=run_id,
            run_dir=run_dir,
            events_path=run_dir / "events.jsonl",
            manifest_path=run_dir / "manifest.json",
            progress_path=run_dir / "progress.json",
            checkpoints_dir=run_dir / "checkpoints",
        )
        if gov.progress_path.exists():
            with open(gov.progress_path, "r", encoding="utf-8") as f:
                gov.progress = json.load(f)
        else:
            gov.progress = {"run_id": run_id, "updated_at": _now_iso(), "stages": {}}
        gov.emit("run_resumed")
        return gov

    def activate(self) -> None:
        global _ACTIVE_EVENTS_PATH
        with _ACTIVE_LOCK:
            _ACTIVE_EVENTS_PATH = self.events_path

    def deactivate(self) -> None:
        global _ACTIVE_EVENTS_PATH
        with _ACTIVE_LOCK:
            if _ACTIVE_EVENTS_PATH == self.events_path:
                _ACTIVE_EVENTS_PATH = None

    def emit(self, event_type: str, **fields) -> None:
        row = {"ts": _now_iso(), "run_id": self.run_id, "event": event_type}
        row.update(fields)
        _append_jsonl(self.events_path, row)

    def mark_stage(
        self,
        stage: str,
        status: str,
        duration_sec: Optional[float] = None,
        metrics: Optional[Dict] = None,
        error: Optional[str] = None,
    ) -> None:
        self.progress.setdefault("stages", {})
        self.progress["stages"][stage] = {
            "status": status,
            "duration_sec": duration_sec,
            "metrics": metrics or {},
            "error": error,
            "updated_at": _now_iso(),
        }
        self.progress["updated_at"] = _now_iso()
        _safe_json_dump(self.progress_path, self.progress)
        self.emit(
            "stage_updated",
            stage=stage,
            status=status,
            duration_sec=duration_sec,
            metrics=metrics or {},
            error=error,
        )

    def completed_stages(self) -> List[str]:
        stages = self.progress.get("stages", {})
        return [k for k, v in stages.items() if v.get("status") == "completed"]

    def save_checkpoint(self, stage: str, state: Dict) -> None:
        ckpt_path = self.checkpoints_dir / f"{stage}.json"
        checkpoint_state = _compact_state_for_checkpoint(state)
        _safe_json_dump(ckpt_path, checkpoint_state)
        self.emit("checkpoint_saved", stage=stage, path=str(ckpt_path))

    def load_latest_checkpoint(self) -> Tuple[Optional[Dict], List[str]]:
        done = self.completed_stages()
        if not done:
            return None, []
        latest = done[-1]
        ckpt_path = self.checkpoints_dir / f"{latest}.json"
        if not ckpt_path.exists():
            return None, done
        with open(ckpt_path, "r", encoding="utf-8") as f:
            state = json.load(f)
        self.emit("checkpoint_loaded", stage=latest, path=str(ckpt_path))
        return state, done
