import json
import tempfile
import unittest
from pathlib import Path

from task1_monthly_prediction.utils.run_governance import RunGovernance


class Task1RunGovernanceTests(unittest.TestCase):
    def test_save_checkpoint_omits_satellite_base64_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            gov = RunGovernance(
                run_id="task1_test",
                run_dir=run_dir,
                events_path=run_dir / "events.jsonl",
                manifest_path=run_dir / "manifest.json",
                progress_path=run_dir / "progress.json",
                checkpoints_dir=run_dir / "checkpoints",
                progress={},
            )

            original_state = {
                "shop_id": "330155",
                "satellite_image_base64": "abc123",
                "other": {"x": 1},
            }
            gov.save_checkpoint("data_prepare", original_state)

            ckpt = run_dir / "checkpoints" / "data_prepare.json"
            payload = json.loads(ckpt.read_text(encoding="utf-8"))

            self.assertIsNone(payload.get("satellite_image_base64"))
            self.assertTrue(payload.get("_satellite_image_base64_omitted"))
            self.assertEqual(payload.get("_satellite_image_base64_len"), 6)
            self.assertEqual(payload.get("shop_id"), "330155")

            # 不应修改原始state对象
            self.assertEqual(original_state["satellite_image_base64"], "abc123")


if __name__ == "__main__":
    unittest.main()
