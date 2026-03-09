#!/bin/bash

echo "=========================================="
echo "店铺定位与销量预测系统 API - 快速启动"
echo "=========================================="
echo ""

# 检查Python版本
echo "1. 检查Python版本..."
python_version=$(python3 --version 2>&1)
if [ $? -eq 0 ]; then
    echo "✓ $python_version"
else
    echo "✗ Python3未安装，请先安装Python 3.8+"
    exit 1
fi

# 检查是否在正确的目录
if [ ! -f "requirements.txt" ]; then
    echo "✗ 请在api目录下运行此脚本"
    exit 1
fi

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo ""
    echo "2. 创建虚拟环境..."
    python3 -m venv venv
    echo "✓ 虚拟环境已创建"
else
    echo ""
    echo "2. 虚拟环境已存在"
fi

# 激活虚拟环境
echo ""
echo "3. 激活虚拟环境..."
source venv/bin/activate
echo "✓ 虚拟环境已激活"

# 安装依赖
echo ""
echo "4. 安装依赖包..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
if [ $? -eq 0 ]; then
    echo "✓ 依赖包安装完成"
else
    echo "✗ 依赖包安装失败"
    exit 1
fi

# 检查数据文件
echo ""
echo "5. 检查数据文件..."
data_ok=true

if [ -f "../data/raw/traffic/matched_with_meshdata_results.csv" ]; then
    echo "✓ 人流数据文件存在"
else
    echo "⚠ 人流数据文件不存在（将使用示例数据）"
    data_ok=false
fi

if [ -d "../results/predictions" ] && [ "$(ls -A ../results/predictions/*.json 2>/dev/null)" ]; then
    echo "✓ 预测报告文件存在"
else
    echo "⚠ 预测报告文件不存在（部分接口可能无法使用）"
    data_ok=false
fi

# 创建.env文件（如果不存在）
if [ ! -f ".env" ]; then
    echo ""
    echo "6. 创建配置文件..."
    cp .env.example .env
    echo "✓ .env文件已创建"
else
    echo ""
    echo "6. 配置文件已存在"
fi

# 显示启动信息
echo ""
echo "=========================================="
echo "准备就绪！"
echo "=========================================="
echo ""
echo "启动命令："
echo "  cd .. && uvicorn api.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "访问地址："
echo "  - API文档: http://localhost:8000/docs"
echo "  - 健康检查: http://localhost:8000/health"
echo "  - 根路径: http://localhost:8000/"
echo ""

if [ "$data_ok" = false ]; then
    echo "⚠ 注意: 部分数据文件缺失，某些接口可能返回示例数据"
    echo ""
fi

# 询问是否立即启动
read -p "是否立即启动服务？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "正在启动服务..."
    echo "按 Ctrl+C 停止服务"
    echo ""
    cd ..
    uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
fi
