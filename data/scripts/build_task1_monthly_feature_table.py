#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
构建任务1标准化月度总表 parquet。

说明：
- 一次性覆盖销量 / 人流 / 促销 / 趋势 / Prompt选择所需信息。
- 运行时只读这张总表，不再依赖分散的小 JSON / 小 parquet。
"""
from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from task1_monthly_prediction.utils.monthly_feature_store import (  # noqa: E402
    MONTHLY_FEATURE_TABLE_PATH,
    write_monthly_feature_table,
)


def main() -> None:
    output_path = write_monthly_feature_table(MONTHLY_FEATURE_TABLE_PATH)
    print(f"已生成任务1标准化月度总表: {output_path}")


if __name__ == "__main__":
    main()
