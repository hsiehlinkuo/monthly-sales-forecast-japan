#!/bin/bash

# 店铺销量预测系统 - 前端兼容启动脚本

set -e

echo "=========================================="
echo "店铺销量预测系统启动（前端兼容模式）"
echo "=========================================="

# macOS OpenMP冲突修复（必需）
export KMP_DUPLICATE_LIB_OK=TRUE

# 检查.env文件
if [ ! -f ".env" ]; then
    echo "错误: .env文件不存在"
    echo "请复制.env.example为.env并配置必要的环境变量"
    exit 1
fi

# 加载环境变量
set -a
source .env
set +a

echo ""
echo "1. 检查环境变量..."
echo "✓ 环境变量已加载"

# 检查Python版本
echo ""
echo "2. 检查Python环境..."
if command -v python3 &> /dev/null; then
    python_version=$(python3 --version 2>&1)
    echo "✓ $python_version"
else
    echo "✗ Python3未安装"
    exit 1
fi

# 检查虚拟环境
echo ""
echo "3. 检查虚拟环境..."
if [ ! -d ".venv" ]; then
    echo "虚拟环境不存在，正在创建..."
    python3 -m venv .venv
    source .venv/bin/activate
    echo "正在安装基础依赖..."
    pip install fastapi uvicorn pydantic pandas python-dotenv
    echo "✓ 基础依赖安装完成"
else
    source .venv/bin/activate
    echo "✓ 虚拟环境已激活"
fi

# 检查基础依赖
echo ""
echo "4. 检查基础依赖..."
missing_deps=0

if ! python -c "import fastapi" 2>/dev/null; then
    echo "⚠ FastAPI未安装，正在安装..."
    pip install fastapi
    missing_deps=1
fi

if ! python -c "import uvicorn" 2>/dev/null; then
    echo "⚠ uvicorn未安装，正在安装..."
    pip install uvicorn
    missing_deps=1
fi

if ! python -c "import pandas" 2>/dev/null; then
    echo "⚠ pandas未安装，正在安装..."
    pip install pandas
    missing_deps=1
fi

if [ $missing_deps -eq 1 ]; then
    echo "✓ 缺失依赖已安装"
else
    echo "✓ 所有基础依赖已安装"
fi

# 检查可选依赖（不强制要求）
echo ""
echo "5. 检查可选依赖..."
optional_missing=0

if ! python -c "import torch" 2>/dev/null; then
    echo "⚠ PyTorch未安装（任务2功能可能受限）"
    optional_missing=1
fi

if ! python -c "import transformers" 2>/dev/null; then
    echo "⚠ transformers未安装（任务2功能可能受限）"
    optional_missing=1
fi

if ! python -c "import faiss" 2>/dev/null; then
    echo "⚠ faiss未安装（任务2功能可能受限）"
    optional_missing=1
fi

if [ $optional_missing -eq 1 ]; then
    echo "注意: 部分可选依赖缺失，但不影响基础API功能"
    echo "      任务2（新店铺预测）将使用模拟数据"
else
    echo "✓ 所有可选依赖已安装"
fi

# 启动前测试
echo ""
echo "6. 启动前测试..."
echo "测试Python模块导入..."

python -c "
try:
    from api.main import app
    print('✓ API模块导入成功')
except Exception as e:
    print(f'✗ API模块导入失败: {e}')
    exit(1)
"

if [ $? -ne 0 ]; then
    echo "API模块导入失败，请检查代码"
    exit 1
fi

# 启动服务
echo ""
echo "=========================================="
echo "启动API服务（前端兼容模式）..."
echo "=========================================="
echo ""
echo "服务配置:"
echo "  - 主机: ${API_HOST:-0.0.0.0}"
echo "  - 端口: ${API_PORT:-8000}"
echo "  - 前端兼容: 是"
echo "  - 认证: 跳过验证（开发模式）"
echo ""
echo "访问地址:"
echo "  - API文档: http://${API_HOST:-0.0.0.0}:${API_PORT:-8000}/docs"
echo "  - 健康检查: http://${API_HOST:-0.0.0.0}:${API_PORT:-8000}/health"
echo "  - 店铺列表: http://${API_HOST:-0.0.0.0}:${API_PORT:-8000}/api/v1/monthly/stores"
echo ""
echo "前端连接配置:"
echo "  - 前端应配置API地址为: http://${API_HOST:-localhost}:${API_PORT:-8000}"
echo "  - 支持CORS跨域请求"
echo "  - 支持前端认证头（但不验证）"
echo ""
echo "按 Ctrl+C 停止服务"
echo "=========================================="
echo ""

# 启动uvicorn
python -m uvicorn api.main:app \
    --host ${API_HOST:-0.0.0.0} \
    --port ${API_PORT:-8000} \
    --reload \
    --log-level info