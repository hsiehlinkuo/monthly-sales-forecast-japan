#!/bin/bash
# 依赖安装脚本

echo "================================"
echo "安装项目依赖"
echo "================================"

# 检查Python版本
echo ""
echo "检查Python版本..."
python3 --version

# 升级pip
echo ""
echo "升级pip..."
python3 -m pip install --upgrade pip

# 优先使用根目录的统一依赖文件
echo ""
echo "安装项目依赖..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    echo "✓ 所有依赖安装完成"
else
    # 如果没有统一文件，分别安装
    echo "未找到根目录requirements.txt，分别安装各模块依赖..."
    
    if [ -f "api/requirements.txt" ]; then
        pip install -r api/requirements.txt
        echo "✓ API依赖安装完成"
    fi
    
    if [ -f "sales_prediction/requirements.txt" ]; then
        pip install -r sales_prediction/requirements.txt
        echo "✓ 预测模块依赖安装完成"
    fi
fi

# 验证关键依赖
echo ""
echo "================================"
echo "验证关键依赖"
echo "================================"

check_module() {
    python3 -c "import $1" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "✓ $1"
    else
        echo "✗ $1 (未安装)"
    fi
}

check_module "fastapi"
check_module "uvicorn"
check_module "pydantic"
check_module "pandas"
check_module "openai"
check_module "numpy"
check_module "langgraph"
check_module "dotenv"

echo ""
echo "================================"
echo "安装完成"
echo "================================"
