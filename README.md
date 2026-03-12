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

# FAISS索引路径
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv
```

### 3. 启动API服务

```bash
./start_api.sh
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
│   ├── task1/                    # 任务1文档
│   └── task2/                    # 任务2文档
│
├── scripts/                      # 脚本工具
│   ├── build_faiss_index.py      # 构建FAISS索引
│   ├── test_task1_api.py         # 测试任务1 API
│   └── test_task2_api.py         # 测试任务2 API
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

详见：[docs/task1/README.md](docs/task1/README.md)

### 任务2：新店铺预测

基于卫星图像和店铺特征的新店铺销量预测系统：
- 卫星图下载（Mapbox）
- SatCLIP特征提取
- FAISS相似度检索（相同店舗立地）
- LLM多轮预测（Top5相似店铺）

详见：[docs/task2/README.md](docs/task2/README.md)

## 📖 API 文档

### 完整文档
- **[API 完整文档](./API_DOCUMENTATION.md)** - 详细的 API 参考手册
- **[快速参考指南](./API_QUICK_REFERENCE.md)** - 快速上手指南
- **[前端集成指南](./docs/FRONTEND_INTEGRATION_GUIDE.md)** - React/Vue 集成示例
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
```

#### 任务2：新店铺预测

```
POST /api/v1/newstore/predict                       # 新店铺预测
GET  /api/v1/newstore/candidate-stores/{location}   # 获取候选店铺
GET  /api/v1/newstore/health                        # 健康检查
```

详细说明请查看 [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)

## 测试

### 测试任务1

```bash
python scripts/test_task1_api.py
```

### 测试任务2

```bash
python scripts/test_task2_api.py
```

## 首次运行

如果是首次运行任务2，需要先构建FAISS索引：

```bash
python scripts/build_faiss_index.py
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

详见：[docs/task2/SERVER_DEPLOYMENT_CHECKLIST.md](docs/task2/SERVER_DEPLOYMENT_CHECKLIST.md)

## 许可证

内部项目
