#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Parquet工具函数（JSON兼容层）

说明：
- 为了兼容现有流程，仍然保留逐月JSON文件
- 同时写入按店铺聚合的Parquet文件，供加载阶段优先读取
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import pandas as pd


def write_payload_parquet(rows: List[Dict], parquet_path: Path, kind: str) -> bool:
    """
    将 payload 列表写入 Parquet。

    rows格式:
    [
      {"month": "202204", "payload": {...}},
      ...
    ]
    """
    if not rows:
        return False

    try:
        parquet_path.parent.mkdir(parents=True, exist_ok=True)
        frame = pd.DataFrame(
            {
                "month": [str(r["month"]) for r in rows],
                "payload_json": [json.dumps(r["payload"], ensure_ascii=False) for r in rows],
                "kind": [kind] * len(rows),
            }
        )
        frame.to_parquet(parquet_path, index=False)
        return True
    except Exception as e:
        print(f"[parquet] 写入失败 {parquet_path.name}: {e}")
        return False

