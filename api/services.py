"""
业务逻辑兼容门面

历史代码通过 `api.services` 引用各类函数和状态。
重构后真实实现已拆分到 `api.service_layer.*`，这里保持稳定导出路径，
确保路由与外部调用不受影响。
"""
import os
import warnings

from .service_layer import *  # noqa: F401,F403
from .service_layer import __all__ as _service_layer_all

if os.getenv("API_WARN_COMPAT_IMPORTS", "false").lower() == "true":
    warnings.warn(
        "`api.services` 为兼容门面，建议迁移到 `api.service_layer` 或路由接口。",
        DeprecationWarning,
        stacklevel=2,
    )

__all__ = list(_service_layer_all)
