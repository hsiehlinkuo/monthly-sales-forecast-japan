import unittest
import api.services as services


class ServicesFacadeTests(unittest.TestCase):
    def test_expected_exports_exist(self):
        expected = [
            "get_all_stores",
            "get_store_by_id",
            "search_stores",
            "get_prediction_report",
            "get_batch_predictions",
            "check_has_reflections",
            "generate_prediction_report_async",
            "PREDICTIONS_ROOT",
            "generating_reports",
            "generating_lock",
            "TASK1_AVAILABLE",
        ]
        for name in expected:
            with self.subTest(name=name):
                self.assertTrue(hasattr(services, name))

    def test_shared_runtime_state_objects_are_mutable(self):
        marker = "__facade_test__"
        services.generating_reports[marker] = "ok"
        self.assertEqual(services.generating_reports.get(marker), "ok")
        services.generating_reports.pop(marker, None)

if __name__ == "__main__":
    unittest.main()
