from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import uvicorn

from .routers import task1_monthly, task2_newstore

app = FastAPI(
    title="店铺销量预测系统",
    description="包含月度销量预测和新店铺预测两个功能",
    version="2.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
