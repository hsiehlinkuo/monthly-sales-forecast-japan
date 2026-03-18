import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from api.service_layer.task1_components import report_generation as rg


class Task1ReportGenerationTests(unittest.IsolatedAsyncioTestCase):
    def test_check_has_reflections_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            reflections_root = Path(tmpdir)
            with patch.object(rg, "TRAIN_MONTHS", ["202401", "202402"]):
                ok = rg.check_has_reflections("330155", reflections_root)
            self.assertFalse(ok)

    def test_generate_prediction_report_uses_skip_train_when_has_reflections(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            project_root = Path(tmpdir)
            with patch.object(rg.subprocess, "run") as mock_run:
                mock_run.return_value.returncode = 0
                ok = rg.generate_prediction_report(
                    "330155",
                    project_root=project_root,
                    check_has_reflections_fn=lambda _sid: True,
                )
            self.assertTrue(ok)
            called_cmd = mock_run.call_args.kwargs.get("args") or mock_run.call_args.args[0]
            self.assertIn("--skip-train", called_cmd)

    async def test_generate_prediction_report_async_fallback_when_unavailable(self):
        called = {"value": False}

        def fallback(_sid):
            called["value"] = True
            return True

        ok = await rg.generate_prediction_report_async(
            "330155",
            task1_available=False,
            quick_predict_async_fn=None,
            fallback_generate_fn=fallback,
            check_has_reflections_fn=lambda _sid: False,
            predictions_root=Path("."),
        )
        self.assertTrue(ok)
        self.assertTrue(called["value"])

    async def test_generate_prediction_report_async_writes_evaluation(self):
        async def quick_predict_async_fn(shop_id: str, skip_train: bool):
            _ = (shop_id, skip_train)
            return {"summary": {"train_samples": 1}}

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            ok = await rg.generate_prediction_report_async(
                "330155",
                task1_available=True,
                quick_predict_async_fn=quick_predict_async_fn,
                fallback_generate_fn=lambda _sid: False,
                check_has_reflections_fn=lambda _sid: True,
                predictions_root=root,
            )
            self.assertTrue(ok)
            out_file = root / "330155_evaluation.json"
            self.assertTrue(out_file.exists())
            payload = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertIn("summary", payload)


if __name__ == "__main__":
    unittest.main()
