# 服务器部署检查清单

## 问题诊断
根据服务器日志，出现以下问题：
1. ❌ `/app/results/predictions` 目录不存在
2. ❌ 缺少 `openai` 模块
3. ❌ `LLM_API_KEY` 环境变量未配置

## 部署步骤

### 1. 创建必要的目录结构
```bash
cd /app
mkdir -p results/predictions
mkdir -p results/reflections
mkdir -p data/processed
mkdir -p data/raw/traffic
mkdir -p data/raw/promotion
mkdir -p data/raw/sales
```

### 2. 安装Python依赖
```bash
cd /app
pip install -r api/requirements.txt
```

或者手动安装缺失的依赖：
```bash
pip install openai numpy scikit-learn matplotlib seaborn python-dotenv
```

### 3. 配置环境变量
创建 `sales_prediction/.env` 文件：
```bash
cd /app
cat > sales_prediction/.env << 'EOF'
# OpenAI API配置
LLM_API_KEY=your_actual_api_key_here
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
EOF
```

**重要：** 将 `your_actual_api_key_here` 替换为实际的API密钥

### 4. 验证配置
```bash
# 检查目录
ls -la /app/results/
ls -la /app/results/predictions/
ls -la /app/results/reflections/

# 检查Python依赖
python3 -c "import openai; print('✓ openai installed')"
python3 -c "import numpy; print('✓ numpy installed')"
python3 -c "import pandas; print('✓ pandas installed')"

# 检查环境变量
python3 << 'EOF'
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path('/app/sales_prediction/.env'))
api_key = os.getenv('LLM_API_KEY')
if api_key and api_key != 'your_actual_api_key_here':
    print('✓ LLM_API_KEY configured')
else:
    print('✗ LLM_API_KEY not configured')
EOF
```

### 5. 重启API服务
```bash
# 停止旧服务
pkill -f "uvicorn api.main:app"

# 启动新服务
cd /app
nohup python3 -m uvicorn api.main:app --host 0.0.0.0 --port 28040 > api.log 2>&1 &

# 查看日志
tail -f api.log
```

### 6. 测试API
```bash
# 测试健康检查
curl http://localhost:28040/health

# 测试店铺列表
curl http://localhost:28040/api/stores

# 测试预测接口（会自动生成报告）
curl http://localhost:28040/api/prediction/330155
```

## 常见问题

### Q1: 路径不存在
**症状：** `PREDICTIONS_ROOT exists: False`
**解决：** 执行步骤1创建目录

### Q2: 模块未找到
**症状：** `ModuleNotFoundError: No module named 'openai'`
**解决：** 执行步骤2安装依赖

### Q3: API密钥未配置
**症状：** `LLM_API_KEY 未设置！`
**解决：** 执行步骤3配置环境变量

### Q4: 预测超时或失败
**症状：** 预测运行很长时间
**说明：** 这是正常的，预测过程可能需要10-30分钟，已移除超时限制

## 文件清单

需要上传到服务器的文件：
- ✅ `api/models.py` (已修复数据类型问题)
- ✅ `api/services.py` (已移除超时限制，添加调试信息)
- ✅ `api/requirements.txt` (已添加所有依赖)
- ✅ `sales_prediction/.env.example` (环境变量模板)

## 验证清单

部署完成后，确认以下项目：
- [ ] 目录结构完整
- [ ] Python依赖已安装
- [ ] 环境变量已配置
- [ ] API服务正常启动
- [ ] 健康检查返回正常
- [ ] 店铺列表可以获取
- [ ] 预测接口可以调用（即使需要等待）
