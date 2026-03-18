# 环境变量配置指南

## 概述

本系统使用`.env`文件管理所有环境变量配置。启动服务时会自动加载`.env`文件中的配置。

## 快速开始

1. 复制示例配置文件：
```bash
cp .env.example .env
```

2. 编辑`.env`文件，填入你的API密钥

3. 检查环境变量配置：
```bash
python scripts/check_env.py
```

4. 启动服务：
```bash
./start_api.sh
# 或直接使用uvicorn
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

## 环境变量说明

### 必需的环境变量（当前代码路径）

#### MAPBOX_TOKEN
- **用途**: 任务2 - 下载新店铺位置的卫星图
- **获取方式**: 
  1. 访问 https://www.mapbox.com/
  2. 注册账号
  3. 在Dashboard中创建Access Token
- **示例**: `sk.eyJ1IjoieW91cl91c2VybmFtZSIsImEiOiJjbG1peGQ5bjMwMzZoMnFvcG5wOXdwd3BxIn0.example_token_string`

#### OPENAI_API_KEY
- **用途**: 任务2 - LLM生成新店铺销量预测（任务1也可复用）
- **获取方式**: 
  1. 访问 https://platform.openai.com/
  2. 注册账号
  3. 在API Keys页面创建密钥
- **示例**: `sk-cTz4e398fa2937113d2914a82e465aefec7bf99bdf8qn6ZB`

#### OPENAI_BASE_URL
- **用途**: OpenAI 兼容接口基础地址（任务1/任务2都会读取）
- **示例**: `https://api.openai.com/v1` 或代理地址

#### OPENAI_MODEL
- **用途**: 模型名称（任务1/任务2都会读取）
- **示例**: `gpt-5.4`

### 可选的环境变量

#### LLM_API_KEY / LLM_BASE_URL / LLM_MODEL
- **用途**: 任务1专用覆盖配置；未设置时会回退使用 `OPENAI_*`
- **说明**: 若 `OPENAI_*` 已完整配置，可不单独设置 `LLM_*`

#### FAISS_INDEX_PATH
- **用途**: FAISS向量索引文件路径
- **默认值**: `vector_db/faiss_index.faiss`

#### METADATA_PATH
- **用途**: 店铺元数据CSV文件路径
- **默认值**: `vector_db/store_metadata.csv`

#### API_HOST
- **用途**: API服务器监听地址
- **默认值**: `0.0.0.0`

#### API_PORT
- **用途**: API服务器监听端口
- **默认值**: `8000`

#### NEWSTORE_FORCE_MOCK_PREDICT
- **用途**: 任务2 `/predict` 应急降级（强制返回 mock）
- **默认值**: `false`

#### TASK2_CLIP_ISOLATE_PROCESS
- **用途**: 任务2 CLIP 进程隔离，避免底层推理崩溃影响主进程
- **默认值**: `true`

#### TASK2_CLIP_MAX_IMAGE_SIDE
- **用途**: 任务2 图像 embedding 前的长边压缩上限
- **默认值**: `1024`

#### TASK2_CLIP_EMBED_TIMEOUT_SEC
- **用途**: 单次 embedding 超时（秒）
- **默认值**: `45`

#### TASK2_IMAGE_EMBED_FALLBACK_POLICY
- **用途**: 图像 embedding 失败时策略（`zero` 或 `raise`）
- **默认值**: `zero`

## 环境变量加载机制

系统在以下位置自动加载`.env`文件：

1. **api/main.py** - API入口点，最先加载
2. **api/config.py** - 配置管理模块
3. **启动脚本** - `start_api.sh` / `start_api_auto.sh` / `start_api_extended_timeout.sh` / `start_api_frontend_compatible.sh`

无论使用哪种方式启动服务，环境变量都会被正确加载。

## 验证配置

### 方法1：使用检查脚本
```bash
python scripts/check_env.py
```

### 方法2：检查API健康状态
```bash
# 启动服务后
curl http://localhost:8000/api/v1/newstore/health
```

如果返回 `{"status":"healthy",...}`，说明环境变量配置正确。

## 常见问题

### Q: 环境变量未设置错误
**错误信息**: `MAPBOX_TOKEN 环境变量未设置`

**解决方案**:
1. 确认`.env`文件存在
2. 确认`.env`文件中有对应的配置项
3. 重启API服务

### Q: API Key无效
**错误信息**: `401 Unauthorized` 或 `Invalid API Key`

**解决方案**:
1. 检查API Key是否正确复制（注意空格）
2. 确认API Key未过期
3. 确认API Key有足够的配额

### Q: 使用代理服务
如果你使用OpenAI代理服务（如GPTSapi），需要配置：
```bash
OPENAI_BASE_URL=https://api.gptsapi.net/v1
OPENAI_API_KEY=你的代理服务密钥
```

## 安全建议

1. **不要提交`.env`文件到Git**
   - `.env`已在`.gitignore`中
   - 只提交`.env.example`作为模板

2. **定期更换API密钥**
   - 特别是在密钥泄露后

3. **使用环境变量而非硬编码**
   - 永远不要在代码中硬编码API密钥

4. **限制API密钥权限**
   - 只授予必要的权限
   - 设置使用配额限制

## 示例配置文件

完整的`.env`文件示例：

```bash
# Mapbox API Token (用于下载卫星图)
MAPBOX_TOKEN=sk.your_mapbox_token_here

# OpenAI API配置（任务1/任务2共用）
OPENAI_API_KEY=sk-your_openai_key_here
OPENAI_BASE_URL=https://api.gptsapi.net/v1
OPENAI_MODEL=gpt-5.4

# 任务1：LLM API配置
LLM_API_KEY=sk-your_llm_key_here
LLM_BASE_URL=https://api.gptsapi.net/v1
LLM_MODEL=gpt-5.4

# FAISS索引路径
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv

# 服务器配置
API_HOST=0.0.0.0
API_PORT=8000

# 任务2稳定性开关（可选）
NEWSTORE_FORCE_MOCK_PREDICT=false
TASK2_CLIP_ISOLATE_PROCESS=true
TASK2_CLIP_MAX_IMAGE_SIDE=1024
TASK2_CLIP_EMBED_TIMEOUT_SEC=45
TASK2_IMAGE_EMBED_FALLBACK_POLICY=zero
```
