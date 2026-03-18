#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API smoke 检查脚本（任务1/任务2）

默认只跑“轻量必检项”。
可通过开关启用较重的预测调用检查。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import requests


@dataclass
class CheckResult:
    name: str
    ok: bool
    status_code: Optional[int]
    duration_ms: int
    detail: str


class SmokeRunner:
    def __init__(self, base_url: str, timeout: int):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.results: list[CheckResult] = []

    def _url(self, path: str) -> str:
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{self.base_url}{path}"

    def _record(self, name: str, ok: bool, status_code: Optional[int], start_ts: float, detail: str):
        self.results.append(
            CheckResult(
                name=name,
                ok=ok,
                status_code=status_code,
                duration_ms=int((time.time() - start_ts) * 1000),
                detail=detail,
            )
        )

    def request_json(
        self,
        name: str,
        method: str,
        path: str,
        *,
        expected_status: tuple[int, ...] = (200,),
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        start_ts = time.time()
        try:
            resp = requests.request(
                method=method.upper(),
                url=self._url(path),
                json=json_body,
                timeout=self.timeout,
            )
            status = resp.status_code
            text = resp.text.strip()
            payload: Optional[Dict[str, Any]] = None
            if text:
                try:
                    payload = resp.json()
                except Exception:
                    payload = None

            if status not in expected_status:
                detail = f"HTTP {status}, expected {expected_status}"
                if payload is not None:
                    detail += f", body={json.dumps(payload, ensure_ascii=False)[:300]}"
                self._record(name, False, status, start_ts, detail)
                return payload

            self._record(name, True, status, start_ts, "ok")
            return payload
        except Exception as exc:
            self._record(name, False, None, start_ts, f"request failed: {exc}")
            return None

    def print_summary(self) -> int:
        print("\n=== Smoke Check Summary ===")
        failed = 0
        for r in self.results:
            icon = "PASS" if r.ok else "FAIL"
            status = f"HTTP {r.status_code}" if r.status_code is not None else "NO_HTTP"
            print(f"[{icon}] {r.name:<38} {status:<10} {r.duration_ms:>5}ms  {r.detail}")
            if not r.ok:
                failed += 1

        total = len(self.results)
        passed = total - failed
        print(f"\nResult: {passed}/{total} passed")
        return 0 if failed == 0 else 1


def build_task2_payload() -> Dict[str, Any]:
    return {
        "latitude": 35.6762,
        "longitude": 139.6503,
        "characteristics": {
            "population": 50000,
            "storeLocation": "商业",
            "storeType": "1",
            "complexFacilities": "有",
            "parkingAvailable": "有",
            "storefrontArea": 150,
            "rent": 500000,
        },
        "poiCounts": {
            "office": 25,
            "industrialLogistics": 8,
            "educationCulture": 12,
            "tourism": 5,
            "retailDining": 45,
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="任务1/任务2 API smoke 检查")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="API 基础地址（默认: http://127.0.0.1:8000）",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="单请求超时秒数（默认: 20）",
    )
    parser.add_argument(
        "--store-id",
        default="330155",
        help="任务1检查使用的店铺ID（默认: 330155）",
    )
    parser.add_argument(
        "--location",
        default="商业",
        help="任务2候选店铺检查的店舗立地（默认: 商业）",
    )
    parser.add_argument(
        "--run-task2-predict",
        action="store_true",
        help="启用任务2 /predict 检查（较重，依赖外部服务）",
    )
    parser.add_argument(
        "--run-task1-predict-now",
        action="store_true",
        help="启用任务1 /predict-now 检查（较重，可能耗时）",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runner = SmokeRunner(base_url=args.base_url, timeout=args.timeout)

    runner.request_json("root health", "GET", "/health")
    stores = runner.request_json("task1 list stores", "GET", "/api/v1/monthly/stores")

    store_id = args.store_id
    if isinstance(stores, list) and stores:
        first = stores[0]
        if isinstance(first, dict) and first.get("storeId"):
            store_id = str(first["storeId"])

    runner.request_json(
        "task1 store detail",
        "GET",
        f"/api/v1/monthly/stores/{store_id}",
    )
    runner.request_json(
        "task1 prediction status",
        "GET",
        f"/api/v1/monthly/prediction/{store_id}/status",
    )
    runner.request_json(
        "task1 runs overview",
        "GET",
        "/api/v1/monthly/runs/overview?scan_limit=50",
    )
    runner.request_json(
        "task1 runs dashboard",
        "GET",
        "/api/v1/monthly/runs/dashboard?scan_limit=50&recent_limit=10",
    )

    runner.request_json(
        "task2 health",
        "GET",
        "/api/v1/newstore/health",
        expected_status=(200, 503),
    )
    runner.request_json(
        "task2 runtime",
        "GET",
        "/api/v1/newstore/runtime",
        expected_status=(200,),
    )
    runner.request_json(
        "task2 candidate stores",
        "GET",
        f"/api/v1/newstore/candidate-stores/{args.location}?limit=5",
        expected_status=(200,),
    )

    if args.run_task2_predict:
        runner.request_json(
            "task2 predict",
            "POST",
            "/api/v1/newstore/predict",
            expected_status=(200, 503),
            json_body=build_task2_payload(),
        )

    if args.run_task1_predict_now:
        runner.request_json(
            "task1 predict-now",
            "POST",
            f"/api/v1/monthly/prediction/{store_id}/predict-now?skip_train=true",
            expected_status=(200, 503),
        )

    return runner.print_summary()


if __name__ == "__main__":
    sys.exit(main())
