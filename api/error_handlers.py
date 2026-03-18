from datetime import datetime
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from api.logger import get_request_id, log_error


def _build_error_payload(
    *,
    status_code: int,
    detail: Any,
    request: Request,
    code: str,
    message: str,
) -> Dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "detail": detail,
            "status_code": status_code,
        },
        "meta": {
            "timestamp": datetime.now().isoformat(),
            "path": request.url.path,
            "method": request.method,
            "request_id": getattr(request.state, "request_id", None) or get_request_id(),
        },
    }


def _detail_to_message(detail: Any) -> str:
    if isinstance(detail, dict):
        msg = detail.get("message")
        return str(msg) if msg else str(detail)
    if isinstance(detail, list):
        return str(detail)
    return str(detail)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def _handle_http_exception(request: Request, exc: HTTPException):
        detail = exc.detail
        payload = _build_error_payload(
            status_code=exc.status_code,
            detail=detail,
            request=request,
            code=f"HTTP_{exc.status_code}",
            message=_detail_to_message(detail),
        )
        return JSONResponse(status_code=exc.status_code, content=payload)

    @app.exception_handler(Exception)
    async def _handle_unexpected_exception(request: Request, exc: Exception):
        log_error(f"[API] 未处理异常: {exc}")
        payload = _build_error_payload(
            status_code=500,
            detail=str(exc),
            request=request,
            code="INTERNAL_ERROR",
            message="Internal Server Error",
        )
        return JSONResponse(status_code=500, content=payload)
