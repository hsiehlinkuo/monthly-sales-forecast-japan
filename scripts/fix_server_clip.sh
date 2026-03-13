#!/bin/bash

# ============================================
# 服务器CLIP模型一键修复脚本
# ============================================

set -e  # 遇到错误立即退出

echo "============================================"
echo "服务器CLIP模型一键修复工具"
echo "============================================"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

cd "$PROJECT_ROOT"

# 1. 检查虚拟环境
echo "[1/5] 检查Python虚拟环境..."
if [ ! -d ".venv" ]; then
    echo "✗ 虚拟环境不存在，请先创建："
    echo "  python3 -m venv .venv"
    exit 1
fi

# 激活虚拟环境
source .venv/bin/activate
echo "✓ 虚拟环境已激活"
echo ""

# 2. 检查.env文件
echo "[2/5] 检查环境变量配置..."
if [ ! -f ".env" ]; then
    echo "✗ .env文件不存在"
    exit 1
fi

# 检查是否有HF_ENDPOINT配置
if grep -q "HF_ENDPOINT" .env; then
    echo "✓ HF_ENDPOINT已配置"
else
    echo "⚠️  添加HF_ENDPOINT配置..."
    echo "" >> .env
    echo "# Hugging Face镜像配置（加速CLIP模型下载）" >> .env
    echo "HF_ENDPOINT=https://hf-mirror.com" >> .env
    echo "✓ 已添加HF_ENDPOINT配置"
fi

# 导出环境变量
export $(grep -v '^#' .env | xargs)
echo ""

# 3. 检查依赖
echo "[3/5] 检查Python依赖..."
if ! python -c "import transformers" 2>/dev/null; then
    echo "⚠️  transformers未安装，正在安装..."
    pip install transformers torch pillow -q
    echo "✓ 依赖安装完成"
else
    echo "✓ 依赖已安装"
fi
echo ""

# 4. 下载CLIP模型
echo "[4/5] 下载CLIP模型..."
if [ -d "$HOME/.cache/huggingface/hub/models--openai--clip-vit-base-patch32" ]; then
    echo "✓ CLIP模型已存在"
    echo "  位置: $HOME/.cache/huggingface/hub/models--openai--clip-vit-base-patch32"
else
    echo "⚠️  CLIP模型不存在，开始下载..."
    python scripts/download_clip_model.py
fi
echo ""

# 5. 重启服务
echo "[5/5] 重启API服务..."
echo "正在停止旧服务..."
pkill -f "uvicorn api.main:app" 2>/dev/null || echo "  (没有运行中的服务)"

echo "正在启动新服务..."
nohup bash start_api_auto.sh > /dev/null 2>&1 &
sleep 3

echo "✓ 服务已重启"
echo ""

# 6. 验证
echo "============================================"
echo "验证修复结果"
echo "============================================"
echo ""

# 等待服务启动
echo "等待服务启动..."
sleep 5

# 测试健康检查
echo "测试任务2健康检查..."
if command -v curl &> /dev/null; then
    HEALTH_RESPONSE=$(curl -s http://localhost:8000/api/v1/newstore/health)
    echo "$HEALTH_RESPONSE" | python -m json.tool 2>/dev/null || echo "$HEALTH_RESPONSE"
    
    if echo "$HEALTH_RESPONSE" | grep -q '"status": "healthy"'; then
        echo ""
        echo "============================================"
        echo "✓ 修复成功！任务2服务正常运行"
        echo "============================================"
        exit 0
    else
        echo ""
        echo "============================================"
        echo "⚠️  服务仍有问题，请查看日志："
        echo "  tail -50 api.log"
        echo "============================================"
        exit 1
    fi
else
    echo "⚠️  curl未安装，无法自动验证"
    echo "请手动测试："
    echo "  curl http://localhost:8000/api/v1/newstore/health"
fi
