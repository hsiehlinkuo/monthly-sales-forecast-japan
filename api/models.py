"""
兼容层：保留历史导入路径 `api.models.*`，实际模型定义已拆分到 `api.schemas`。

重构目标：
- 将任务1/任务2模型按领域拆分，降低单文件复杂度。
- 对外保持零破坏，历史代码无需改动导入语句。
"""
import os
import warnings

from . import schemas as _schemas
from .schemas import *  # noqa: F401,F403

if os.getenv("API_WARN_COMPAT_IMPORTS", "false").lower() == "true":
    warnings.warn(
        "`api.models` 为兼容导入层，建议迁移到 `api.schemas`。",
        DeprecationWarning,
        stacklevel=2,
    )

__all__ = list(getattr(_schemas, "__all__", []))
