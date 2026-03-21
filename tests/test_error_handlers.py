import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from api.main import app


class ErrorHandlersTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_http_exception_is_wrapped_with_standard_payload(self):
        with patch(
            "api.routers.task1_monthly.get_store_payload",
            side_effect=HTTPException(status_code=404, detail="not found"),
        ):
            resp = self.client.get("/api/v1/monthly/stores/UNKNOWN")

        self.assertEqual(resp.status_code, 404)
        payload = resp.json()
        self.assertFalse(payload["success"])
        self.assertEqual(payload["error"]["code"], "HTTP_404")
        self.assertEqual(payload["error"]["detail"], "not found")
        self.assertEqual(payload["error"]["status_code"], 404)
        self.assertEqual(payload["meta"]["path"], "/api/v1/monthly/stores/UNKNOWN")
        self.assertTrue(payload["meta"]["request_id"])
        self.assertEqual(resp.headers.get("X-Request-ID"), payload["meta"]["request_id"])

    def test_router_raised_500_is_wrapped_with_standard_payload(self):
        with patch(
            "api.routers.task2_newstore.predict_new_store_api",
            side_effect=RuntimeError("boom"),
        ):
            resp = self.client.post(
                "/api/v1/newstore/predict",
                json={
                    "latitude": 35.0,
                    "longitude": 139.0,
                    "characteristics": {
                        "population": 1000,
                        "storeLocation": "住宅",
                        "storeType": "1",
                        "complexFacilities": "有",
                        "parkingAvailable": "有",
                        "storefrontArea": 80,
                        "rent": 200000,
                    },
                },
            )

        self.assertEqual(resp.status_code, 500)
        payload = resp.json()
        self.assertFalse(payload["success"])
        self.assertEqual(payload["error"]["code"], "HTTP_500")
        self.assertEqual(payload["error"]["detail"], "预测失败: boom")
        self.assertEqual(payload["meta"]["path"], "/api/v1/newstore/predict")
        self.assertTrue(payload["meta"]["request_id"])
        self.assertEqual(resp.headers.get("X-Request-ID"), payload["meta"]["request_id"])

    def test_request_id_header_is_propagated(self):
        req_id = "req-123456"
        with patch(
            "api.routers.task1_monthly.list_stores_payload",
            return_value=[],
        ):
            resp = self.client.get("/api/v1/monthly/stores", headers={"X-Request-ID": req_id})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("X-Request-ID"), req_id)


if __name__ == "__main__":
    unittest.main()
