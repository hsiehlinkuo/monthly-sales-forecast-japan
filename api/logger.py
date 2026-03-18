"""
统一的日志工具
为所有print语句添加时间戳
"""
from contextvars import ContextVar, Token
from datetime import datetime
from typing import Optional


_REQUEST_ID_CTX: ContextVar[Optional[str]] = ContextVar("request_id", default=None)


def set_request_id(request_id: Optional[str]) -> Token:
    """设置当前上下文request_id。"""
    return _REQUEST_ID_CTX.set(request_id)


def reset_request_id(token: Token) -> None:
    """重置request_id上下文。"""
    _REQUEST_ID_CTX.reset(token)


def get_request_id() -> Optional[str]:
    """获取当前上下文request_id。"""
    return _REQUEST_ID_CTX.get()


def log(message: str, level: str = "INFO"):
    """
    打印带时间戳的日志
    
    Args:
        message: 日志消息
        level: 日志级别 (INFO, WARNING, ERROR, DEBUG)
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    request_id = get_request_id()
    req_segment = f" [req:{request_id}]" if request_id else ""
    print(f"[{timestamp}] [{level}]{req_segment} {message}", flush=True)


def log_info(message: str):
    """打印INFO级别日志"""
    log(message, "INFO")


def log_warning(message: str):
    """打印WARNING级别日志"""
    log(message, "WARNING")


def log_error(message: str):
    """打印ERROR级别日志"""
    log(message, "ERROR")


def log_debug(message: str):
    """打印DEBUG级别日志"""
    log(message, "DEBUG")


def log_success(message: str):
    """打印SUCCESS级别日志"""
    log(message, "SUCCESS")
