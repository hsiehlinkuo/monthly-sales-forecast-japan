import unittest
from unittest.mock import patch

from task1_monthly_prediction.parallel_training import ParallelTrainingOptimizer


class _FakeGov:
    def __init__(self, completed=None):
        self._completed = set(completed or [])
        self.events = []
        self.marked = []
        self.saved = []

    def completed_stages(self):
        return self._completed

    def emit(self, name, **kwargs):
        self.events.append((name, kwargs))

    def mark_stage(self, stage, status, **kwargs):
        self.marked.append((stage, status, kwargs))

    def save_checkpoint(self, stage, state):
        self.saved.append((stage, dict(state)))


class Task1ParallelTrainingTests(unittest.TestCase):
    def test_run_state_update_stage_updates_and_saves(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        optimizer._run_state_update_stage(gov, state, "data_check", lambda: {"a": 1})
        self.assertEqual(state["a"], 1)
        self.assertEqual(len(gov.saved), 1)
        self.assertEqual(gov.saved[0][0], "data_check")

    def test_run_state_update_stage_skipped(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov(completed={"data_check"})
        state = {"existing": 1}

        optimizer._run_state_update_stage(gov, state, "data_check", lambda: {"a": 1})
        self.assertNotIn("a", state)
        self.assertEqual(len(gov.saved), 0)

    def test_run_required_state_stage_success(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        ok = optimizer._run_required_state_stage(gov, state, "data_check", lambda: {"a": 1})
        self.assertTrue(ok)
        self.assertEqual(state["a"], 1)
        self.assertFalse(any(name == "pipeline_failed" for name, _ in gov.events))

    def test_run_required_state_stage_failure(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        ok = optimizer._run_required_state_stage(gov, state, "data_prepare", lambda: {"error": "boom"})
        self.assertFalse(ok)
        self.assertEqual(state["error"], "boom")
        self.assertIn(("data_prepare", "failed", {"error": "boom"}), gov.marked)
        self.assertIn(
            ("pipeline_failed", {"stage": "data_prepare", "error": "boom"}),
            gov.events,
        )

    def test_run_cached_dict_stage_uses_cache_when_skipped(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov(completed={"train_preload"})
        state = {"_tmp_train_month_data": {"202401": {"month": "202401"}}}

        out = optimizer._run_cached_dict_stage(
            gov,
            state,
            stage="train_preload",
            tmp_key="_tmp_train_month_data",
            fn=lambda: {"unexpected": {}},
        )
        self.assertEqual(out, {"202401": {"month": "202401"}})
        self.assertEqual(len(gov.saved), 0)

    def test_run_cached_dict_stage_normalizes_none(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        out = optimizer._run_cached_dict_stage(
            gov,
            state,
            stage="train_preload",
            tmp_key="_tmp_train_month_data",
            fn=lambda: None,
        )
        self.assertEqual(out, {})
        self.assertEqual(state["_tmp_train_month_data"], {})
        self.assertEqual(gov.saved[-1][0], "train_preload")

    def test_run_train_stages_returns_reflections_when_reflect_skipped(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {"train_months": ["202401"], "reflections": {"202301": {"ok": True}}}

        with patch.object(
            optimizer,
            "_run_cached_dict_stage",
            side_effect=[{"202401": {"month": "202401"}}, {"202401": {"predicted_level": 3}}],
        ), patch.object(optimizer, "_stage_exec", return_value=(None, True)):
            reflections = optimizer._run_train_stages(gov, state)

        self.assertEqual(reflections, {"202301": {"ok": True}})

    def test_run_train_stages_updates_state_when_reflect_done(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {"train_months": ["202401"]}

        with patch.object(
            optimizer,
            "_run_cached_dict_stage",
            side_effect=[{"202401": {"month": "202401"}}, {"202401": {"predicted_level": 3}}],
        ), patch.object(
            optimizer,
            "_stage_exec",
            return_value=(
                ({"202401": {"summary": "x"}}, [{"month": "202401", "predicted_level": 3}]),
                False,
            ),
        ):
            reflections = optimizer._run_train_stages(gov, state)

        self.assertEqual(reflections, {"202401": {"summary": "x"}})
        self.assertIn("reflections", state)
        self.assertIn("train_results", state)
        self.assertTrue(any(stage == "train_reflect" for stage, _ in gov.saved))

    def test_run_predict_initial_stage_skipped_uses_cache(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {"_tmp_predict_initial_dict": {"202501": {"predicted_level": 3}}}

        with patch.object(optimizer, "_stage_exec", return_value=(None, True)):
            out = optimizer._run_predict_initial_stage(
                gov,
                state,
                ["202501"],
                {"202501": {"month": "202501"}},
            )

        self.assertEqual(out, {"202501": {"predicted_level": 3}})
        self.assertEqual(len(gov.saved), 0)

    def test_run_predict_initial_stage_updates_and_saves(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        with patch.object(
            optimizer,
            "_stage_exec",
            return_value=({"202501": {"predicted_level": 5}}, False),
        ), patch.object(
            optimizer,
            "build_predict_initial_results",
            return_value=[{"month": "202501"}],
        ):
            out = optimizer._run_predict_initial_stage(
                gov,
                state,
                ["202501"],
                {"202501": {"month": "202501"}},
            )

        self.assertEqual(out, {"202501": {"predicted_level": 5}})
        self.assertEqual(state["_tmp_predict_initial_dict"], {"202501": {"predicted_level": 5}})
        self.assertEqual(state["predict_results_initial"], [{"month": "202501"}])
        self.assertTrue(any(stage == "predict_initial" for stage, _ in gov.saved))

    def test_run_predict_reflection_stage_skipped(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        with patch.object(optimizer, "_stage_exec", return_value=(None, True)):
            optimizer._run_predict_reflection_stage(
                gov,
                state,
                ["202501"],
                {"202501": {"month": "202501"}},
                {"202501": {"predicted_level": 5}},
                {"202401": {"x": 1}},
            )

        self.assertNotIn("predict_results_with_reflection", state)
        self.assertEqual(len(gov.saved), 0)

    def test_run_predict_reflection_stage_updates_and_saves(self):
        optimizer = ParallelTrainingOptimizer(max_workers=2)
        gov = _FakeGov()
        state = {}

        with patch.object(
            optimizer,
            "_stage_exec",
            return_value=([{"month": "202501"}], False),
        ):
            optimizer._run_predict_reflection_stage(
                gov,
                state,
                ["202501"],
                {"202501": {"month": "202501"}},
                {"202501": {"predicted_level": 5}},
                {"202401": {"x": 1}},
            )

        self.assertEqual(state["predict_results_with_reflection"], [{"month": "202501"}])
        self.assertTrue(any(stage == "predict_reflection" for stage, _ in gov.saved))


if __name__ == "__main__":
    unittest.main()
