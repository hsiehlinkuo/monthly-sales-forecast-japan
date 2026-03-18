# 店铺销量预测系统

## 项目概述

本系统包含两个独立的预测任务：

1. **任务1：月度销量预测** - 基于历史数据预测现有店铺的月度销量
2. **任务2：新店铺预测** - 基于卫星图像和店铺特征预测新店铺的销量

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并填写配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# Mapbox Token（用于下载卫星图）
MAPBOX_TOKEN=your_mapbox_token_here

# OpenAI API配置
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.gptsapi.net/v1
OPENAI_MODEL=gpt-5.4

# FAISS索引路径
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv

# 发布应急开关（可选）
# true 时 Task2 /predict 强制返回 mock 结果，不走重型链路
NEWSTORE_FORCE_MOCK_PREDICT=false

# Task2 图像embedding稳态配置（可选）
# 进程隔离执行CLIP，避免底层推理崩溃影响API主进程
TASK2_CLIP_ISOLATE_PROCESS=true
# 图片长边压缩上限，降低大图内存抖动
TASK2_CLIP_MAX_IMAGE_SIDE=1024
# CLIP embedding超时（秒）
TASK2_CLIP_EMBED_TIMEOUT_SEC=45
# embedding失败策略：zero=降级为零向量继续；raise=直接报错
TASK2_IMAGE_EMBED_FALLBACK_POLICY=zero
```

### 3. 启动API服务

开发环境（热重载）：

```bash
./start_api.sh
```

服务器/生产环境（长期运行，推荐）：

```bash
./start_api_auto.sh
```

访问地址：
- API文档: http://localhost:8000/docs
- 任务1: http://localhost:8000/api/v1/monthly
- 任务2: http://localhost:8000/api/v1/newstore

## 项目结构

```
月度销量预测材料_副本3/
├── api/                          # 统一的FastAPI入口
│   ├── main.py                   # 主API应用
│   └── routers/                  # API路由
│       ├── task1_monthly.py      # 任务1路由
│       └── task2_newstore.py     # 任务2路由
│
├── task1_monthly_prediction/     # 任务1：月度销量预测
│   ├── nodes/                    # LangGraph节点
│   └── utils/                    # 工具函数
│
├── task2_newstore_prediction/    # 任务2：新店铺预测
│   ├── models/                   # 数据模型
│   ├── services/                 # 业务服务
│   └── utils/                    # 工具函数
│
├── data/                         # 数据文件
│   └── TotalStoreDataTable.xlsx
│
├── vector_db/                    # FAISS向量数据库
│   ├── faiss_index.faiss
│   └── store_metadata.csv
│
├── docs/                         # 文档
│   ├── ENVIRONMENT_SETUP.md      # 环境配置说明
│   ├── STARTUP_SCRIPTS.md        # 启动脚本说明
│   └── API_SMOKE_CHECKLIST.md    # API冒烟检查清单
│
├── scripts/                      # 脚本工具
│   ├── build_vector_index.py     # 构建FAISS索引
│   └── smoke_api_checks.py       # API冒烟检查
│
├── requirements.txt              # 统一依赖
├── start_api.sh                  # 启动脚本
└── README.md                     # 本文件
```

## 任务说明

### 任务1：月度销量预测

基于LangGraph构建的智能预测系统，通过多节点工作流实现：
- 数据检查与准备
- 历史数据加载
- LLM预测
- 结果评估与反思

详见：[TASK1_REFACTOR_GUIDE.md](./TASK1_REFACTOR_GUIDE.md)

### 任务2：新店铺预测

基于卫星图像和店铺特征的新店铺销量预测系统：
- 卫星图下载（Mapbox）
- SatCLIP特征提取
- FAISS相似度检索（相同店舗立地）
- LLM多轮预测（Top5相似店铺）

详见：[TASK2_REFACTOR_GUIDE.md](./TASK2_REFACTOR_GUIDE.md)

## 📖 API 文档

### 完整文档
- **[API 完整文档](./API_DOCUMENTATION.md)** - 详细的 API 参考手册
- **[前后端集成说明](./FRONTEND_BACKEND_INTEGRATION.md)** - 参数映射与接口对接说明
- **[发布基线（2026-03-18）](./docs/RELEASE_BASELINE_2026-03-18.md)** - 当前重构收口与发布验证结果
- **[Postman 测试集合](./postman_collection.json)** - 可导入的 API 测试集合
- **[在线文档](http://localhost:8000/docs)** - Swagger UI（需先启动服务）

### API端点概览

#### 任务1：月度销量预测

```
GET  /api/v1/monthly/stores                         # 获取店铺列表
GET  /api/v1/monthly/stores/search?q={keyword}      # 搜索店铺
GET  /api/v1/monthly/stores/{store_id}              # 获取店铺信息
GET  /api/v1/monthly/prediction/{store_id}          # 获取预测报告
POST /api/v1/monthly/prediction/{store_id}/generate # 触发生成（异步）
GET  /api/v1/monthly/prediction/{store_id}/status   # 检查状态
POST /api/v1/monthly/prediction/batch               # 批量预测
GET  /api/v1/monthly/runs/overview                  # Task1运行总览（状态+耗时）
GET  /api/v1/monthly/runs/dashboard                 # Task1单页看板数据（时间线+失败摘要）
GET  /api/v1/monthly/runs                           # 查看Task1运行记录
GET  /api/v1/monthly/runs/{run_id}/manifest         # 运行配置快照
GET  /api/v1/monthly/runs/{run_id}/progress         # 阶段进度
GET  /api/v1/monthly/runs/{run_id}/events           # 结构化事件
GET  /api/v1/monthly/runs/{run_id}/checkpoints      # 可用断点
GET  /api/v1/monthly/runs/{run_id}/checkpoints/{stage} # 指定断点内容
```

#### 任务2：新店铺预测

```
POST /api/v1/newstore/predict                       # 新店铺预测
GET  /api/v1/newstore/candidate-stores/{location}   # 获取候选店铺
GET  /api/v1/newstore/health                        # 健康检查
GET  /api/v1/newstore/runtime                       # 运行时状态（预热/最近预测耗时）
POST /api/v1/newstore/warmup                        # 触发后台预热（可选）
```

详细说明请查看 [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)

## 测试

### 单元测试

```bash
python -m unittest discover -s tests -v
```

### API冒烟检查（推荐）

```bash
python scripts/smoke_api_checks.py
```

可选重型检查（依赖外部服务）：

```bash
python scripts/smoke_api_checks.py --run-task2-predict --run-task1-predict-now
```

详细说明见：[docs/API_SMOKE_CHECKLIST.md](./docs/API_SMOKE_CHECKLIST.md)

## 首次运行

如果是首次运行任务2，需要先构建FAISS索引：

```bash
python scripts/build_vector_index.py
```

这将：
1. 读取 `data/TotalStoreDataTable.xlsx`
2. 下载所有店铺的卫星图
3. 使用SatCLIP提取特征
4. 构建FAISS索引
5. 保存到 `vector_db/`

**注意**：首次构建可能需要30-60分钟（354个店铺）

## 技术栈

- **FastAPI**: Web框架
- **LangGraph**: 任务1工作流引擎
- **SatCLIP**: 卫星图像特征提取
- **FAISS**: 向量相似度检索
- **OpenAI API**: LLM预测
- **Mapbox**: 卫星图下载

## 开发

### 添加新功能

1. 任务1相关功能：修改 `task1_monthly_prediction/` 和 `api/routers/task1_monthly.py`
2. 任务2相关功能：修改 `task2_newstore_prediction/` 和 `api/routers/task2_newstore.py`

### 运行测试

```bash
pytest tests/
```

## 部署

详见：[docs/STARTUP_SCRIPTS.md](./docs/STARTUP_SCRIPTS.md)
Systemd 长期运行部署： [docs/SYSTEMD_DEPLOYMENT.md](./docs/SYSTEMD_DEPLOYMENT.md)

服务器建议使用进程守护（systemd/supervisor/docker），不要仅靠前台 shell 会话。

## 许可证

内部项目
