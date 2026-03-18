import unittest
from unittest.mock import patch

from api.service_layer import task1_service


class Task1ServiceLayerTests(unittest.TestCase):
    def test_task1_module_available_via_api_adapter(self):
        self.assertTrue(task1_service.TASK1_AVAILABLE)
        self.assertIsNotNone(task1_service.quick_predict_async)
        self.assertIsNotNone(task1_service.run_prediction_async)

    def test_get_prediction_report_transforms_payload(self):
        with patch(
            "api.service_layer.task1_service.load_prediction_report",
            return_value={"raw": "payload"},
        ) as mock_load, patch(
            "api.service_layer.task1_service.transform_report_to_frontend_format",
            return_value={"frontend": True},
        ) as mock_transform:
            payload = task1_service.get_prediction_report("330155")

        self.assertEqual(payload, {"frontend": True})
        mock_load.assert_called_once_with("330155", auto_generate=False)
        mock_transform.assert_called_once_with({"raw": "payload"})

    def test_get_batch_predictions_filters_missing_reports(self):
        with patch(
            "api.service_layer.task1_service.get_prediction_report",
            side_effect=[{"storeId": "330155"}, None, {"storeId": "271122"}],
        ) as mock_get:
            payload = task1_service.get_batch_predictions(["330155", "330999", "271122"])

        self.assertEqual(
            payload,
            [{"storeId": "330155"}, {"storeId": "271122"}],
        )
        self.assertEqual(mock_get.call_count, 3)


if __name__ == "__main__":
    unittest.main()
