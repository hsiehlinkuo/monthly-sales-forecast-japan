#!/bin/bash

# 店铺销量预测系统 - 统一启动脚本

set -e

echo "=========================================="
echo "店铺销量预测系统启动"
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

# 检查关键环境变量
echo ""
echo "1. 检查环境变量..."
required_vars=("MAPBOX_TOKEN" "OPENAI_API_KEY" "OPENAI_BASE_URL" "OPENAI_MODEL")
missing_vars=()

for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        missing_vars+=("$var")
    fi
done

if [ ${#missing_vars[@]} -gt 0 ]; then
    echo "错误: 以下环境变量未设置:"
    printf '  - %s\n' "${missing_vars[@]}"
    echo "请在.env文件中配置这些变量"
    exit 1
fi
echo "✓ 关键环境变量已设置"

# LLM_API_KEY 可选（任务1会回退使用 OPENAI_API_KEY）
if [ -z "${LLM_API_KEY}" ]; then
    echo "⚠ LLM_API_KEY 未设置，将回退使用 OPENAI_API_KEY"
fi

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
    echo "警告: 虚拟环境不存在，正在创建..."
    python3 -m venv .venv
    source .venv/bin/activate
    echo "正在安装依赖（首次运行）..."
    pip install -r requirements.txt
else
    source .venv/bin/activate
    echo "✓ 虚拟环境已激活"
    
    # 快速检查关键依赖
    echo ""
    echo "4. 检查关键依赖..."
    missing_deps=0
    
    if ! python -c "import fastapi" 2>/dev/null; then
        echo "⚠ FastAPI未安装"
        missing_deps=1
    fi
    
    if ! python -c "import torch" 2>/dev/null; then
        echo "⚠ PyTorch未安装"
        missing_deps=1
    fi
    
    if ! python -c "import langgraph" 2>/dev/null; then
        echo "⚠ langgraph未安装（任务1预测功能需要）"
        missing_deps=1
    fi
    
    if [ $missing_deps -eq 1 ]; then
        echo ""
        read -p "是否安装缺失的依赖? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            pip install -r requirements.txt
        else
            echo "跳过依赖安装，继续启动..."
            echo "注意: 缺少依赖可能导致部分功能不可用"
        fi
    else
        echo "✓ 关键依赖已安装"
    fi
fi

# 检查数据文件
echo ""
echo "5. 检查数据文件..."
if [ -f "data/TotalStoreDataTable.xlsx" ]; then
    echo "✓ 数据文件存在"
else
    echo "⚠ 数据文件不存在"
fi

# 检查FAISS索引
if [ -f "$FAISS_INDEX_PATH" ]; then
    echo "✓ FAISS索引存在"
else
    echo "⚠ FAISS索引文件不存在: $FAISS_INDEX_PATH"
    echo "  任务2功能可能无法正常工作"
    echo "  请运行: python scripts/build_vector_index.py"
fi

# 启动服务
echo ""
echo "=========================================="
echo "启动API服务..."
echo "=========================================="
echo ""
echo "访问地址:"
echo "  - API文档: http://${API_HOST:-0.0.0.0}:${API_PORT:-8000}/docs"
echo "  - 任务1: http://${API_HOST:-0.0.0.0}:${API_PORT:-8000}/api/v1/monthly"
echo "  - 任务2: http://${API_HOST:-0.0.0.0}:${API_PORT:-8000}/api/v1/newstore"
echo ""
echo "按 Ctrl+C 停止服务"
echo "=========================================="
echo ""

# 启动uvicorn
python -m uvicorn api.main:app --host ${API_HOST:-0.0.0.0} --port ${API_PORT:-8000} --reload
