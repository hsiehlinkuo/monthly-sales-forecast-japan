import unittest
import warnings
from unittest.mock import patch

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

    def test_legacy_task2_wrappers_delegate_with_deprecation(self):
        with patch(
            "api.service_layer.task2_legacy_service.create_new_store",
            return_value="ok-create",
        ) as mock_create, warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", DeprecationWarning)
            out = services.create_new_store("req")
        self.assertEqual(out, "ok-create")
        mock_create.assert_called_once_with("req")
        self.assertTrue(any(issubclass(w.category, DeprecationWarning) for w in caught))

        with patch(
            "api.service_layer.task2_legacy_service.find_similar_stores",
            return_value=["s1"],
        ) as mock_find, warnings.catch_warnings(record=True) as caught2:
            warnings.simplefilter("always", DeprecationWarning)
            out2 = services.find_similar_stores(35.0, 139.0)
        self.assertEqual(out2, ["s1"])
        mock_find.assert_called_once_with(35.0, 139.0)
        self.assertTrue(any(issubclass(w.category, DeprecationWarning) for w in caught2))

        with patch(
            "api.service_layer.task2_legacy_service.predict_new_store",
            return_value={"ok": True},
        ) as mock_predict, warnings.catch_warnings(record=True) as caught3:
            warnings.simplefilter("always", DeprecationWarning)
            out3 = services.predict_new_store("pos_1", {"k": 1})
        self.assertEqual(out3, {"ok": True})
        mock_predict.assert_called_once_with("pos_1", {"k": 1})
        self.assertTrue(any(issubclass(w.category, DeprecationWarning) for w in caught3))


if __name__ == "__main__":
    unittest.main()
