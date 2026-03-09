#!/bin/bash

# 店铺定位与销量预测系统 API 启动脚本

echo "启动店铺定位与销量预测系统 API..."

# 检查是否安装了依赖
if ! python -c "import fastapi" 2>/dev/null; then
    echo "正在安装依赖..."
    pip install -r requirements.txt
fi

# 启动服务
echo "服务启动在 http://localhost:8000"
echo "API文档: http://localhost:8000/docs"
echo ""

uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
