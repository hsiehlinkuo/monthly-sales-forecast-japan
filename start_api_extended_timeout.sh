#!/bin/bash

# 兼容入口：历史脚本名保留
# 当前建议统一使用 start_api_auto.sh（生产模式，无 --reload）

set -e

echo "============================================================"
echo "start_api_extended_timeout.sh 已兼容重定向到 start_api_auto.sh"
echo "============================================================"
echo "说明：当前 start_api_auto.sh 默认已启用 900s keep-alive 超时配置。"
echo ""

# 若调用方未显式设置，则沿用历史“扩展超时”默认值
export UVICORN_TIMEOUT_KEEP_ALIVE="${UVICORN_TIMEOUT_KEEP_ALIVE:-900}"
export UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN="${UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN:-30}"

exec ./start_api_auto.sh
