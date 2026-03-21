import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from api.main import app


class Task1MonthlyRouterTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_list_stores_delegates(self):
        with patch(
            "api.routers.task1_monthly.list_stores_payload",
            return_value=[
                {
                    "storeId": "330155",
                    "storeName": "蒲田店",
                    "latitude": 35.5,
                    "longitude": 139.6,
                    "address": None,
                    "prefecture": None,
                    "city": None,
                }
            ],
        ):
            resp = self.client.get("/api/v1/monthly/stores")
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(payload[0]["storeId"], "330155")

    def test_get_store_404(self):
        with patch(
            "api.routers.task1_monthly.get_store_payload",
            side_effect=HTTPException(status_code=404, detail="not found"),
        ):
            resp = self.client.get("/api/v1/monthly/stores/UNKNOWN")
        self.assertEqual(resp.status_code, 404)

    def test_get_prediction_delegates(self):
        with patch(
            "api.routers.task1_monthly.get_prediction_or_start_payload",
            return_value={
                "storeId": "330155",
                "storeName": "蒲田店",
                "status": "generating",
                "message": "预测任务已创建，正在生成中",
                "errorMetrics": {"mae": 0.0, "mape": 0.0, "wmape": 0.0},
                "monthlyData": [],
                "generatedAt": "2026-03-18T00:00:00",
                "isPlaceholder": True,
                "hasReflections": False,
                "estimatedTime": "10秒",
            },
        ):
            resp = self.client.get("/api/v1/monthly/prediction/330155")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "generating")

    def test_generate_delegates(self):
        with patch(
            "api.routers.task1_monthly.schedule_prediction_generation",
            return_value={"status": "generating", "store_id": "330155"},
        ):
            resp = self.client.post("/api/v1/monthly/prediction/330155/generate")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "generating")

    def test_batch_prediction_delegates(self):
        with patch(
            "api.routers.task1_monthly.batch_prediction_payload",
            return_value=[
                {
                    "storeId": "330155",
                    "storeName": "蒲田店",
                    "errorMetrics": {"mae": 0.0, "mape": 0.0, "wmape": 0.0},
                    "monthlyData": [],
                    "generatedAt": "2026-03-18T00:00:00",
                }
            ],
        ) as mock_batch:
            resp = self.client.post(
                "/api/v1/monthly/prediction/batch",
                json={"storeIds": ["330155"]},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()[0]["storeId"], "330155")
        self.assertEqual(mock_batch.call_args.args[0], ["330155"])
        self.assertEqual(len(mock_batch.call_args.args), 2)

    def test_batch_prediction_422_when_store_ids_missing(self):
        resp = self.client.post("/api/v1/monthly/prediction/batch", json={})
        self.assertEqual(resp.status_code, 422)

    def test_predict_now_delegates(self):
        with patch(
            "api.routers.task1_monthly.predict_now_payload",
            new=AsyncMock(return_value={"status": "success", "store_id": "330155"}),
        ):
            resp = self.client.post("/api/v1/monthly/prediction/330155/predict-now")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "success")

    def test_get_prediction_process_delegates(self):
        with patch(
            "api.routers.task1_monthly.get_prediction_process_payload",
            return_value={
                "store_id": "330155",
                "lifecycle": {"store_id": "330155", "status": "generating", "message": "预测中"},
                "report": {
                    "storeId": "330155",
                    "storeName": "蒲田店",
                    "errorMetrics": {"mae": 0.0, "mape": 0.0, "wmape": 0.0},
                    "monthlyData": [],
                    "generatedAt": "2026-03-18T00:00:00",
                    "status": "generating",
                    "isPlaceholder": True,
                },
                "latest_run": {
                    "run_id": "task1_x",
                    "status": "running",
                    "created_at": "2026-03-18T10:00:00",
                    "updated_at": "2026-03-18T10:01:00",
                    "mode": "parallel",
                },
                "progress": {"run_id": "task1_x", "stages": {}},
                "events": {"run_id": "task1_x", "total": 0, "limit": 200, "offset": 0, "events": []},
                "checkpoints": {"run_id": "task1_x", "count": 0, "checkpoints": []},
                "poll_after_seconds": 3,
            },
        ):
            resp = self.client.get("/api/v1/monthly/prediction/330155/process")
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(payload["store_id"], "330155")
        self.assertEqual(payload["lifecycle"]["status"], "generating")

    def test_list_runs_delegates(self):
        with patch(
            "api.routers.task1_monthly.list_task1_runs_payload",
            return_value={
                "total": 1,
                "limit": 20,
                "offset": 0,
                "runs": [
                    {
                        "run_id": "task1_x",
                        "created_at": None,
                        "updated_at": None,
                        "shop_id": None,
                        "shop_name": None,
                        "mode": None,
                        "status": "completed",
                        "stage_count": 1,
                        "completed_stage_count": 1,
                    }
                ],
            },
        ):
            resp = self.client.get("/api/v1/monthly/runs")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["runs"][0]["run_id"], "task1_x")

    def test_get_run_progress_delegates(self):
        with patch(
            "api.routers.task1_monthly.get_task1_run_progress_payload",
            return_value={"run_id": "task1_x", "stages": {}},
        ):
            resp = self.client.get("/api/v1/monthly/runs/task1_x/progress")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["run_id"], "task1_x")

    def test_get_runs_overview_delegates(self):
        with patch(
            "api.routers.task1_monthly.get_task1_runs_overview_payload",
            return_value={
                "scan_limit": 50,
                "shop_id_filter": None,
                "total_runs": 1,
                "status_counts": {"completed": 1, "running": 0, "failed": 0, "unknown": 0},
                "latest_run": {
                    "run_id": "task1_x",
                    "created_at": None,
                    "updated_at": None,
                    "shop_id": None,
                    "shop_name": None,
                    "mode": None,
                    "status": "completed",
                    "stage_count": 1,
                    "completed_stage_count": 1,
                },
                "latest_failed_run": None,
                "key_stage_metrics": {},
                "active_prediction_jobs": [],
            },
        ):
            resp = self.client.get("/api/v1/monthly/runs/overview?scan_limit=50")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["total_runs"], 1)

    def test_get_runs_dashboard_delegates(self):
        with patch(
            "api.routers.task1_monthly.get_task1_runs_dashboard_payload",
            return_value={
                "scan_limit": 50,
                "recent_limit": 10,
                "shop_id_filter": None,
                "overview": {
                    "scan_limit": 50,
                    "shop_id_filter": None,
                    "total_runs": 1,
                    "status_counts": {"completed": 1},
                    "latest_run": {
                        "run_id": "task1_x",
                        "created_at": None,
                        "updated_at": None,
                        "shop_id": None,
                        "shop_name": None,
                        "mode": None,
                        "status": "completed",
                        "stage_count": 1,
                        "completed_stage_count": 1,
                    },
                    "latest_failed_run": None,
                    "key_stage_metrics": {},
                    "active_prediction_jobs": [],
                },
                "timeline": [],
                "failure_summary": [],
            },
        ):
            resp = self.client.get("/api/v1/monthly/runs/dashboard?scan_limit=50&recent_limit=10")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["overview"]["total_runs"], 1)

    def test_get_run_checkpoint_delegates(self):
        with patch(
            "api.routers.task1_monthly.get_task1_run_checkpoint_payload",
            return_value={"current_phase": "train"},
        ):
            resp = self.client.get("/api/v1/monthly/runs/task1_x/checkpoints/data_check")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["current_phase"], "train")


if __name__ == "__main__":
    unittest.main()
