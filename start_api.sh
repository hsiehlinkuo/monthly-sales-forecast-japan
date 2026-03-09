#!/bin/bash

echo "=========================================="
echo "店铺定位与销量预测系统 API - 启动"
echo "=========================================="
echo ""

# 检查Python版本
echo "1. 检查Python环境..."
if command -v python3 &> /dev/null; then
    python_version=$(python3 --version 2>&1)
    echo "✓ $python_version"
else
    echo "✗ Python3未安装"
    exit 1
fi

# 检查是否安装了依赖
echo ""
echo "2. 检查依赖..."
if python3 -c "import fastapi" 2>/dev/null; then
    echo "✓ FastAPI已安装"
else
    echo "⚠ FastAPI未安装，正在安装依赖..."
    pip3 install -r api/requirements.txt
fi

# 检查数据文件
echo ""
echo "3. 检查数据文件..."
if [ -f "data/raw/traffic/matched_with_meshdata_results.csv" ]; then
    echo "✓ 人流数据文件存在"
else
    echo "⚠ 人流数据文件不存在（将使用示例数据）"
fi

if [ -d "results/predictions" ] && [ "$(ls -A results/predictions/*.json 2>/dev/null)" ]; then
    echo "✓ 预测报告文件存在"
else
    echo "⚠ 预测报告文件不存在（部分接口可能无法使用）"
fi

# 启动服务
echo ""
echo "=========================================="
echo "启动服务..."
echo "=========================================="
echo ""
echo "访问地址："
echo "  - API文档: http://localhost:8000/docs"
echo "  - 健康检查: http://localhost:8000/health"
echo ""
echo "按 Ctrl+C 停止服务"
echo ""

# 启动uvicorn
python3 -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
