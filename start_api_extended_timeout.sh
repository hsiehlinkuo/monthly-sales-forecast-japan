#!/bin/bash

# 启动API服务器（扩展超时配置）
# 用于任务2新店铺预测，因为LLM调用需要较长时间

echo "============================================================"
echo "启动API服务器（扩展超时配置）"
echo "============================================================"

# macOS OpenMP冲突修复（必需）
export KMP_DUPLICATE_LIB_OK=TRUE
echo "✓ 已设置 KMP_DUPLICATE_LIB_OK=TRUE"

# 加载环境变量
if [ -f .env ]; then
    echo "加载环境变量..."
    export $(cat .env | grep -v '^#' | xargs)
    echo "✓ 环境变量已加载"
else
    echo "✗ 错误: .env 文件不存在"
    exit 1
fi

# 检查必需的环境变量
if [ -z "$MAPBOX_TOKEN" ]; then
    echo "✗ 错误: MAPBOX_TOKEN 未设置"
    exit 1
fi

if [ -z "$OPENAI_API_KEY" ]; then
    echo "✗ 错误: OPENAI_API_KEY 未设置"
    exit 1
fi

echo ""
echo "环境变量检查:"
echo "  MAPBOX_TOKEN: ${MAPBOX_TOKEN:0:20}..."
echo "  OPENAI_API_KEY: ${OPENAI_API_KEY:0:20}..."
echo "  OPENAI_BASE_URL: ${OPENAI_BASE_URL:-https://api.gptsapi.net/v1}"
echo ""

echo "启动配置:"
echo "  Host: 0.0.0.0"
echo "  Port: 8000"
echo "  Timeout: 900秒 (15分钟)"
echo "  Workers: 1"
echo ""

echo "============================================================"
echo "API服务器启动中..."
echo "============================================================"
echo ""
echo "提示: 任务2预测可能需要2-5分钟，请耐心等待"
echo "      可以在另一个终端运行测试脚本:"
echo "      python scripts/test_task2_realtime.py"
echo ""

# 启动uvicorn，配置扩展超时
# --timeout-keep-alive: 保持连接的超时时间
# --timeout-graceful-shutdown: 优雅关闭的超时时间
python -m uvicorn api.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --timeout-keep-alive 900 \
    --timeout-graceful-shutdown 30 \
    --log-level info
