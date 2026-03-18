from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import uvicorn
from pathlib import Path
from dotenv import load_dotenv
import os
import uuid
from .error_handlers import register_exception_handlers
from .logger import (
    log_debug,
    log_info,
    log_warning,
    reset_request_id,
    set_request_id,
)

# 加载根目录的.env文件（在导入routers之前）
root_env = Path(__file__).resolve().parent.parent / ".env"
if root_env.exists():
    load_dotenv(root_env)
    log_info(f"✓ 已加载环境变量文件: {root_env}")
else:
    log_warning(f"⚠ 未找到环境变量文件: {root_env}")

# macOS OpenMP冲突修复（必须在导入torch等库之前设置）
if not os.getenv("KMP_DUPLICATE_LIB_OK"):
    os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
    log_info("✓ 已设置 KMP_DUPLICATE_LIB_OK=TRUE（修复macOS OpenMP冲突）")

from .routers import task1_monthly, task2_newstore

app = FastAPI(
    title="店铺销量预测系统",
    description="包含月度销量预测和新店铺预测两个功能",
    version="2.0.0"
)
register_exception_handlers(app)

# CORS配置 - 允许前端的认证头
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOW_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
allow_credentials = True
if "*" in cors_origins and allow_credentials:
    log_warning("⚠ CORS_ALLOW_ORIGINS 包含 '*'，已自动关闭 allow_credentials 避免浏览器拦截")
    allow_credentials = False

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加认证中间件 - 兼容前端的JWT token
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    request_id = (
        request.headers.get("X-Request-ID")
        or request.headers.get("x-request-id")
        or uuid.uuid4().hex
    )
    request.state.request_id = request_id
    request_id_token = set_request_id(request_id)

    # 获取Authorization头
    auth_header = request.headers.get("Authorization")
    clientid_header = request.headers.get("clientid")
    
    # 仅在显式开启时打印调试日志，避免输出敏感信息
    if os.getenv("DEBUG_REQUEST_LOG", "false").lower() == "true":
        log_debug(f"Request: {request.method} {request.url}")
        if auth_header:
            log_debug("Authorization: <redacted>")
        if clientid_header:
            log_debug(f"ClientID: {clientid_header}")
    
    # 暂时跳过认证验证，直接放行所有请求
    # 在生产环境中，这里应该验证JWT token的有效性
    
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        reset_request_id(request_id_token)

# 注册路由
app.include_router(
    task1_monthly.router,
    prefix="/api/v1/monthly",
    tags=["任务1：月度销量预测"]
)

app.include_router(
    task2_newstore.router,
    prefix="/api/v1/newstore",
    tags=["任务2：新店铺预测"]
)

# 兼容某些前端将 VITE_API_BASE_URL 配置为 `.../api` 后又拼接 `/api/v1/...` 的情况。
# 开启后可同时支持 `/api/v1/*` 与 `/api/api/v1/*` 两套路径。
if os.getenv("ENABLE_DOUBLE_API_PREFIX_ALIAS", "true").lower() == "true":
    app.include_router(
        task1_monthly.router,
        prefix="/api/api/v1/monthly",
        include_in_schema=False,
    )
    app.include_router(
        task2_newstore.router,
        prefix="/api/api/v1/newstore",
        include_in_schema=False,
    )


@app.on_event("startup")
async def task2_startup_warmup():
    """
    可选的任务2后台预热。
    默认关闭，开启方式：TASK2_WARMUP_ON_STARTUP=true
    """
    if os.getenv("TASK2_WARMUP_ON_STARTUP", "false").lower() != "true":
        return

    from .service_layer.task2_service import start_task2_warmup

    start_task2_warmup(force=False, background=True)


@app.get("/")
async def root():
    return {
        "service": "店铺销量预测系统",
        "version": "2.0.0",
        "tasks": {
            "task1": {
                "name": "月度销量预测",
                "endpoint": "/api/v1/monthly",
                "docs": "/docs#/任务1：月度销量预测"
            },
            "task2": {
                "name": "新店铺预测",
                "endpoint": "/api/v1/newstore",
                "docs": "/docs#/任务2：新店铺预测"
            }
        }
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
