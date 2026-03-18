import json
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path

from api.service_layer.task1_components.report_loading import load_prediction_report


class Task1ReportLoadingTests(unittest.TestCase):
    def test_load_existing_report(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            report_file = root / "330155_evaluation.json"
            report_file.write_text(json.dumps({"k": 1}), encoding="utf-8")

            out = load_prediction_report(
                "330155",
                auto_generate=False,
                predictions_root=root,
                transform_report_format_fn=lambda data: {"wrapped": data["k"]},
                generating_lock=threading.Lock(),
                generating_reports={},
                generate_prediction_report_fn=lambda _sid: False,
            )
            self.assertEqual(out, {"wrapped": 1})

    def test_return_generating_when_already_generating(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            generating_reports = {"330155": datetime.now()}
            out = load_prediction_report(
                "330155",
                auto_generate=True,
                predictions_root=root,
                transform_report_format_fn=lambda data: data,
                generating_lock=threading.Lock(),
                generating_reports=generating_reports,
                generate_prediction_report_fn=lambda _sid: False,
            )
            self.assertEqual(out["status"], "generating")

    def test_auto_generate_success_then_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            lock = threading.Lock()
            reports = {}

            def generate_fn(store_id: str):
                (root / f"{store_id}_evaluation.json").write_text(
                    json.dumps({"shop_id": store_id}), encoding="utf-8"
                )
                return True

            out = load_prediction_report(
                "330155",
                auto_generate=True,
                predictions_root=root,
                transform_report_format_fn=lambda data: {"shop_id": data["shop_id"]},
                generating_lock=lock,
                generating_reports=reports,
                generate_prediction_report_fn=generate_fn,
            )
            self.assertEqual(out["shop_id"], "330155")
            self.assertNotIn("330155", reports)


if __name__ == "__main__":
    unittest.main()
