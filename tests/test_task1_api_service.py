import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from api.service_layer import task1_api_service as svc
from api.service_layer.runtime import generating_reports


class _FakeBackgroundTasks:
    def __init__(self):
        self.tasks = []

    def add_task(self, fn, *args, **kwargs):
        self.tasks.append((fn, args, kwargs))


class Task1ApiServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        generating_reports.clear()

    def tearDown(self):
        generating_reports.clear()

    def test_batch_prediction_payload_requires_store_ids(self):
        with self.assertRaises(HTTPException) as ctx:
            svc.batch_prediction_payload([], _FakeBackgroundTasks())
        self.assertEqual(ctx.exception.status_code, 400)

    def test_batch_prediction_payload_appends_generating_placeholders(self):
        bg = _FakeBackgroundTasks()
        with patch.object(
            svc,
            "get_batch_predictions",
            return_value=[{"storeId": "330155"}],
        ) as mock_existing, patch.object(
            svc,
            "get_prediction_or_start_payload",
            return_value={
                "storeId": "330999",
                "storeName": "测试店",
                "errorMetrics": {"mae": 0.0, "mape": 0.0, "wmape": 0.0},
                "monthlyData": [],
                "generatedAt": "2026-03-20T00:00:00",
                "status": "generating",
                "isPlaceholder": True,
            },
        ) as mock_start:
            payload = svc.batch_prediction_payload(["330155", "330999"], bg)

        self.assertEqual([item["storeId"] for item in payload], ["330155", "330999"])
        mock_existing.assert_called_once_with(["330155", "330999"])
        mock_start.assert_called_once_with("330999", bg)

    def test_get_prediction_or_start_payload_returns_existing_report(self):
        bg = _FakeBackgroundTasks()
        with patch.object(svc, "get_prediction_report", return_value={"storeId": "330155"}):
            payload = svc.get_prediction_or_start_payload("330155", bg)
        self.assertEqual(payload["storeId"], "330155")
        self.assertEqual(len(bg.tasks), 0)

    def test_get_prediction_or_start_payload_starts_generation(self):
        bg = _FakeBackgroundTasks()
        with patch.object(svc, "get_prediction_report", return_value=None), patch.object(
            svc, "check_has_reflections", return_value=True
        ):
            payload = svc.get_prediction_or_start_payload("330155", bg)
        self.assertEqual(payload["storeId"], "330155")
        self.assertIn("errorMetrics", payload)
        self.assertEqual(payload["errorMetrics"]["wmape"], 0.0)
        self.assertEqual(len(bg.tasks), 1)
        self.assertIn("330155", generating_reports)

    def test_schedule_prediction_generation_exists(self):
        bg = _FakeBackgroundTasks()
        with patch.object(svc, "_report_exists", return_value=True):
            payload = svc.schedule_prediction_generation("330155", bg)
        self.assertEqual(payload["status"], "exists")
        self.assertEqual(len(bg.tasks), 0)

    def test_get_prediction_status_payload_generating(self):
        generating_reports["330155"] = datetime.now()
        with patch.object(svc, "_report_exists", return_value=False):
            payload = svc.get_prediction_status_payload("330155")
        self.assertEqual(payload["status"], "generating")
        self.assertIn("elapsed_seconds", payload)

    async def test_predict_now_payload_unavailable(self):
        with patch.object(svc, "TASK1_AVAILABLE", False):
            with self.assertRaises(HTTPException) as ctx:
                await svc.predict_now_payload("330155", skip_train=True)
        self.assertEqual(ctx.exception.status_code, 503)

    async def test_predict_now_payload_success(self):
        bg = _FakeBackgroundTasks()
        with tempfile.TemporaryDirectory() as tmp:
            predictions_root = Path(tmp)
            (predictions_root / "330155_evaluation.json").write_text(
                json.dumps({"summary": {"train_samples": 1}}, ensure_ascii=False),
                encoding="utf-8",
            )
            with patch.object(svc, "TASK1_AVAILABLE", True), patch.object(
                svc,
                "PREDICTIONS_ROOT",
                predictions_root,
            ):
                payload = await svc.predict_now_payload("330155", skip_train=True, background_tasks=bg)
        self.assertEqual(payload["status"], "success")
        self.assertIn("evaluation", payload)

    async def test_predict_now_payload_uses_input_code_specific_artifact(self):
        bg = _FakeBackgroundTasks()
        with tempfile.TemporaryDirectory() as tmp:
            predictions_root = Path(tmp)
            (predictions_root / "330155_42_evaluation.json").write_text(
                json.dumps({"summary": {"train_samples": 2}}, ensure_ascii=False),
                encoding="utf-8",
            )
            with patch.object(svc, "TASK1_AVAILABLE", True), patch.object(
                svc,
                "PREDICTIONS_ROOT",
                predictions_root,
            ):
                payload = await svc.predict_now_payload(
                    "330155",
                    skip_train=True,
                    input_code="42",
                    background_tasks=bg,
                )
        self.assertEqual(payload["status"], "success")
        self.assertEqual(payload["evaluation"]["summary"]["train_samples"], 2)

    async def test_predict_now_payload_uses_workflow_error_detail(self):
        with patch.object(svc, "TASK1_AVAILABLE", True), patch.object(
            svc,
            "PREDICTIONS_ROOT",
            Path(tempfile.mkdtemp()),
        ):
            with self.assertRaises(HTTPException) as ctx:
                await svc.predict_now_payload("330155", skip_train=True, background_tasks=None)
        self.assertEqual(ctx.exception.status_code, 500)
        self.assertIn("后台任务上下文", str(ctx.exception.detail))

    async def test_predict_now_payload_starts_background_when_missing(self):
        bg = _FakeBackgroundTasks()
        started = []
        with patch.object(svc, "TASK1_AVAILABLE", True), patch.object(
            svc,
            "PREDICTIONS_ROOT",
            Path(tempfile.mkdtemp()),
        ), patch.object(
            svc,
            "_start_background_generation",
            side_effect=lambda store_id, background_tasks, skip_train=None: started.append(
                (store_id, background_tasks, skip_train)
            ),
        ):
            payload = await svc.predict_now_payload("330155", skip_train=False, background_tasks=bg)
        self.assertEqual(payload["status"], "generating")
        self.assertEqual(started[0][0], "330155")
        self.assertIs(started[0][1], bg)
        self.assertFalse(started[0][2])

    def test_get_prediction_status_payload_rejects_invalid_input_code(self):
        with self.assertRaises(HTTPException) as ctx:
            svc.get_prediction_status_payload("330155", input_code="99")
        self.assertEqual(ctx.exception.status_code, 400)

    def test_list_task1_runs_payload_and_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)
            run_a = runs_root / "task1_20260318_a"
            run_a.mkdir(parents=True)
            (run_a / "manifest.json").write_text(
                json.dumps(
                    {
                        "run_id": "task1_20260318_a",
                        "shop_id": "330155",
                        "shop_name": "蒲田店",
                        "created_at": "2026-03-18T10:00:00",
                        "mode": "parallel",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (run_a / "progress.json").write_text(
                json.dumps(
                    {
                        "updated_at": "2026-03-18T10:05:00",
                        "stages": {
                            "data_check": {"status": "completed"},
                            "evaluate": {"status": "completed"},
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            run_b = runs_root / "task1_20260318_b"
            run_b.mkdir(parents=True)
            (run_b / "manifest.json").write_text(
                json.dumps(
                    {
                        "run_id": "task1_20260318_b",
                        "shop_id": "271122",
                        "shop_name": "布施駅前店",
                        "created_at": "2026-03-18T11:00:00",
                        "mode": "parallel",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (run_b / "progress.json").write_text(
                json.dumps(
                    {
                        "updated_at": "2026-03-18T11:05:00",
                        "stages": {
                            "data_check": {"status": "running"},
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch.object(svc, "TASK1_RUNS_ROOT", runs_root):
                payload = svc.list_task1_runs_payload(limit=10, offset=0)
                self.assertEqual(payload["total"], 2)
                self.assertEqual(len(payload["runs"]), 2)

                filtered = svc.list_task1_runs_payload(limit=10, offset=0, shop_id="330155")
                self.assertEqual(filtered["total"], 1)
                self.assertEqual(filtered["runs"][0]["shop_id"], "330155")
                self.assertEqual(filtered["runs"][0]["status"], "completed")

    def test_list_task1_runs_payload_marks_stale_running_as_failed(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)
            run_dir = runs_root / "task1_stale"
            run_dir.mkdir(parents=True)
            (run_dir / "manifest.json").write_text(
                json.dumps({"run_id": "task1_stale", "shop_id": "330155"}, ensure_ascii=False),
                encoding="utf-8",
            )
            (run_dir / "progress.json").write_text(
                json.dumps(
                    {
                        "updated_at": "2026-03-18T10:00:00",
                        "stages": {"predict_initial": {"status": "running"}},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch.object(svc, "TASK1_RUNS_ROOT", runs_root), patch.object(
                svc,
                "STALE_RUN_TIMEOUT",
                timedelta(minutes=1),
            ):
                payload = svc.list_task1_runs_payload(limit=10, offset=0)

            self.assertEqual(payload["runs"][0]["status"], "failed")

    def test_run_manifest_progress_events_and_checkpoint_payloads(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)
            run_id = "task1_20260318_x"
            run_dir = runs_root / run_id
            ckpt_dir = run_dir / "checkpoints"
            ckpt_dir.mkdir(parents=True)

            (run_dir / "manifest.json").write_text(
                json.dumps({"run_id": run_id, "shop_id": "330155"}, ensure_ascii=False),
                encoding="utf-8",
            )
            (run_dir / "progress.json").write_text(
                json.dumps({"run_id": run_id, "stages": {}}, ensure_ascii=False),
                encoding="utf-8",
            )
            (run_dir / "events.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"event": "run_started", "ts": "2026-03-18T10:00:00"}, ensure_ascii=False),
                        json.dumps({"event": "stage_updated", "stage": "data_check"}, ensure_ascii=False),
                    ]
                ),
                encoding="utf-8",
            )
            (ckpt_dir / "data_check.json").write_text(
                json.dumps({"current_phase": "train"}, ensure_ascii=False),
                encoding="utf-8",
            )

            with patch.object(svc, "TASK1_RUNS_ROOT", runs_root):
                manifest = svc.get_task1_run_manifest_payload(run_id)
                self.assertEqual(manifest["run_id"], run_id)

                progress = svc.get_task1_run_progress_payload(run_id)
                self.assertEqual(progress["run_id"], run_id)

                events = svc.list_task1_run_events_payload(run_id=run_id, limit=1, offset=0)
                self.assertEqual(events["total"], 2)
                self.assertEqual(len(events["events"]), 1)

                checkpoints = svc.list_task1_run_checkpoints_payload(run_id)
                self.assertEqual(checkpoints["count"], 1)
                self.assertEqual(checkpoints["checkpoints"][0]["stage"], "data_check")

                checkpoint = svc.get_task1_run_checkpoint_payload(run_id=run_id, stage="data_check")
                self.assertEqual(checkpoint["current_phase"], "train")

    def test_get_task1_run_payloads_sanitize_absolute_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)
            run_id = "task1_path"
            run_dir = runs_root / run_id
            ckpt_dir = run_dir / "checkpoints"
            ckpt_dir.mkdir(parents=True)

            (run_dir / "manifest.json").write_text(
                json.dumps(
                    {"run_id": run_id, "shop_id": "330155", "cwd": "/Users/xiepingguo/Desktop/demo"},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (run_dir / "progress.json").write_text(
                json.dumps(
                    {
                        "run_id": run_id,
                        "updated_at": "2026-03-18T10:00:00",
                        "stages": {
                            "data_check": {
                                "status": "completed",
                                "path": "/Users/xiepingguo/Desktop/demo/data/raw/satellite/330155.png",
                            }
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (run_dir / "events.jsonl").write_text(
                json.dumps(
                    {
                        "event": "checkpoint_saved",
                        "path": "/Users/xiepingguo/Desktop/demo/results/runs/task1_path/checkpoints/data_check.json",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (ckpt_dir / "data_check.json").write_text(
                json.dumps(
                    {"path": "/Users/xiepingguo/Desktop/demo/data/raw/satellite/330155.png"},
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch.object(svc, "TASK1_RUNS_ROOT", runs_root):
                manifest = svc.get_task1_run_manifest_payload(run_id)
                progress = svc.get_task1_run_progress_payload(run_id)
                events = svc.list_task1_run_events_payload(run_id=run_id, limit=10, offset=0)
                checkpoint = svc.get_task1_run_checkpoint_payload(run_id=run_id, stage="data_check")

            self.assertEqual(manifest["cwd"], "demo")
            self.assertEqual(progress["stages"]["data_check"]["path"], "data/raw/satellite/330155.png")
            self.assertEqual(events["events"][0]["path"], "results/runs/task1_path/checkpoints/data_check.json")
            self.assertEqual(checkpoint["path"], "data/raw/satellite/330155.png")

    def test_get_task1_run_manifest_payload_404_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(svc, "TASK1_RUNS_ROOT", Path(tmp)):
            with self.assertRaises(HTTPException) as ctx:
                svc.get_task1_run_manifest_payload("not_exist")
            self.assertEqual(ctx.exception.status_code, 404)

    def test_get_task1_runs_overview_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)

            run_new = runs_root / "task1_new"
            (run_new / "checkpoints").mkdir(parents=True)
            (run_new / "manifest.json").write_text(
                json.dumps({"run_id": "task1_new", "shop_id": "330155", "shop_name": "蒲田店"}, ensure_ascii=False),
                encoding="utf-8",
            )
            (run_new / "progress.json").write_text(
                json.dumps(
                    {
                        "stages": {
                            "train_predict": {
                                "status": "failed",
                                "duration_sec": 2.1,
                                "error": "llm timeout",
                                "updated_at": "2026-03-18T12:00:00",
                            },
                            "data_check": {"status": "completed", "duration_sec": 0.8},
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            run_old = runs_root / "task1_old"
            (run_old / "checkpoints").mkdir(parents=True)
            (run_old / "manifest.json").write_text(
                json.dumps({"run_id": "task1_old", "shop_id": "330155", "shop_name": "蒲田店"}, ensure_ascii=False),
                encoding="utf-8",
            )
            (run_old / "progress.json").write_text(
                json.dumps(
                    {
                        "stages": {
                            "train_predict": {"status": "completed", "duration_sec": 1.2},
                            "data_check": {"status": "completed", "duration_sec": 0.6},
                        }
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch.object(svc, "TASK1_RUNS_ROOT", runs_root), patch.object(
                svc,
                "generating_reports",
                {"330155": datetime.now()},
            ):
                payload = svc.get_task1_runs_overview_payload(scan_limit=10, shop_id="330155")

            self.assertEqual(payload["total_runs"], 2)
            self.assertEqual(payload["status_counts"]["failed"], 1)
            self.assertEqual(payload["latest_failed_run"]["failed_stage"], "train_predict")
            self.assertIn("train_predict", payload["key_stage_metrics"])
            self.assertGreaterEqual(len(payload["active_prediction_jobs"]), 1)

    def test_get_task1_runs_dashboard_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs_root = Path(tmp)
            run_dir = runs_root / "task1_dash"
            run_dir.mkdir(parents=True)
            (run_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "run_id": "task1_dash",
                        "shop_id": "330155",
                        "shop_name": "蒲田店",
                        "created_at": "2026-03-18T10:00:00",
                        "mode": "parallel",
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (run_dir / "progress.json").write_text(
                json.dumps(
                    {
                        "updated_at": "2026-03-18T10:05:00",
                        "stages": {
                            "data_check": {"status": "completed", "duration_sec": 0.5},
                            "train_predict": {
                                "status": "failed",
                                "duration_sec": 2.0,
                                "error": "llm timeout",
                                "updated_at": "2026-03-18T10:05:00",
                            },
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch.object(svc, "TASK1_RUNS_ROOT", runs_root):
                payload = svc.get_task1_runs_dashboard_payload(
                    scan_limit=50,
                    recent_limit=10,
                    shop_id="330155",
                )

            self.assertEqual(payload["scan_limit"], 50)
            self.assertEqual(payload["recent_limit"], 10)
            self.assertEqual(payload["overview"]["total_runs"], 1)
            self.assertEqual(len(payload["timeline"]), 1)
            self.assertEqual(payload["timeline"][0]["run_id"], "task1_dash")
            self.assertEqual(payload["failure_summary"][0]["failed_stage"], "train_predict")

    def test_get_prediction_process_payload_aggregates(self):
        bg = _FakeBackgroundTasks()
        with patch.object(
            svc,
            "get_prediction_or_start_payload",
            return_value={
                "storeId": "330155",
                "storeName": "蒲田店",
                "errorMetrics": {"mae": 0.0, "mape": 0.0, "wmape": 0.0},
                "monthlyData": [],
                "generatedAt": "2026-03-18T00:00:00",
                "status": "generating",
                "isPlaceholder": True,
            },
        ), patch.object(
            svc,
            "get_prediction_status_payload",
            return_value={"store_id": "330155", "status": "generating", "message": "预测中"},
        ), patch.object(
            svc,
            "list_task1_runs_payload",
            return_value={
                "total": 1,
                "limit": 1,
                "offset": 0,
                "runs": [
                    {
                        "run_id": "task1_x",
                        "status": "running",
                        "created_at": "2026-03-18T10:00:00",
                        "updated_at": "2026-03-18T10:01:00",
                        "mode": "parallel",
                    }
                ],
            },
        ), patch.object(
            svc,
            "get_task1_run_progress_payload",
            return_value={"run_id": "task1_x", "updated_at": "2026-03-18T10:01:00", "stages": {}},
        ), patch.object(
            svc,
            "list_task1_run_events_payload",
            return_value={"run_id": "task1_x", "total": 1, "limit": 200, "offset": 0, "events": []},
        ), patch.object(
            svc,
            "list_task1_run_checkpoints_payload",
            return_value={"run_id": "task1_x", "count": 0, "checkpoints": []},
        ):
            payload = svc.get_prediction_process_payload("330155", bg)

        self.assertEqual(payload["store_id"], "330155")
        self.assertEqual(payload["lifecycle"]["status"], "generating")
        self.assertEqual(payload["latest_run"]["run_id"], "task1_x")
        self.assertEqual(payload["poll_after_seconds"], 3)


if __name__ == "__main__":
    unittest.main()
