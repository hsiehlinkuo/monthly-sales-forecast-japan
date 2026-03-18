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


def _warn_legacy_task2(name: str) -> None:
    warnings.warn(
        f"`api.services.{name}` 为旧版兼容接口，建议迁移到 /api/v1/newstore 新接口",
        DeprecationWarning,
        stacklevel=2,
    )


def create_new_store(*args, **kwargs):
    _warn_legacy_task2("create_new_store")
    from .service_layer.task2_legacy_service import create_new_store as _impl

    return _impl(*args, **kwargs)


def find_similar_stores(*args, **kwargs):
    _warn_legacy_task2("find_similar_stores")
    from .service_layer.task2_legacy_service import find_similar_stores as _impl

    return _impl(*args, **kwargs)


def predict_new_store(*args, **kwargs):
    _warn_legacy_task2("predict_new_store")
    from .service_layer.task2_legacy_service import predict_new_store as _impl

    return _impl(*args, **kwargs)


__all__ = list(_service_layer_all) + [
    "create_new_store",
    "find_similar_stores",
    "predict_new_store",
]
