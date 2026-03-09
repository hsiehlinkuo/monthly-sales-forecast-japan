# 店铺定位与销量预测系统 API

基于 FastAPI 实现的店铺定位与销量预测系统后端接口。

## 🚀 快速开始

### 方式一：使用快速启动脚本（推荐）

```bash
cd api
./quick_start.sh
```

脚本会自动：
- 检查Python环境
- 创建虚拟环境
- 安装依赖
- 检查数据文件
- 启动服务

### 方式二：手动启动

```bash
cd api

# 1. 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动服务
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### 访问服务

启动后访问以下地址：

- **API文档（Swagger UI）**: http://localhost:8000/docs
- **API文档（ReDoc）**: http://localhost:8000/redoc
- **健康检查**: http://localhost:8000/health
- **根路径**: http://localhost:8000/

## 📚 功能特性

### 店铺管理（3个接口）

- `GET /api/stores` - 获取所有店铺列表
- `GET /api/stores/{storeId}` - 根据店铺ID获取店铺信息
- `GET /api/stores/search?q={keyword}` - 搜索店铺

### 预测报告（2个接口）

- `GET /api/prediction/{storeId}` - 获取店铺预测报告
- `POST /api/prediction/batch` - 批量获取预测报告

### 新店铺预测（2个接口）

- `POST /api/new-stores` - 创建新的店铺位置
- `POST /api/new-stores/{positionId}/predict` - 为新店铺生成销量预测

## 📁 项目结构

```
api/
├── __init__.py                    # 包初始化
├── main.py                        # FastAPI应用主文件
├── models.py                      # Pydantic数据模型
├── services.py                    # 业务逻辑服务层
├── config.py                      # 配置管理
├── requirements.txt               # 依赖包列表
│
├── README.md                      # 项目说明（本文件）
├── DEPLOYMENT.md                  # 部署指南
├── FRONTEND_INTEGRATION.md        # 前端对接文档
├── HANDOVER_CHECKLIST.md          # 交付清单
│
├── .env.example                   # 环境变量示例
├── Dockerfile                     # Docker配置
├── docker-compose.yml             # Docker Compose配置
│
├── test_api.py                    # API测试脚本
├── quick_start.sh                 # 快速启动脚本
└── run.sh                         # 启动脚本
```

## 🔧 配置说明

### 环境变量

复制 `.env.example` 为 `.env` 并根据需要修改：

```env
# API配置
API_HOST=0.0.0.0
API_PORT=8000

# CORS配置（多个域名用逗号分隔）
CORS_ORIGINS=http://localhost:3000,http://localhost:5173

# 日志级别
LOG_LEVEL=INFO
```

### 数据文件要求

API需要以下数据文件：

1. **店铺信息**: `data/raw/traffic/matched_with_meshdata_results.csv`
   - 包含店铺ID、名称、经纬度等信息

2. **预测报告**: `results/predictions/{store_id}_annual_report.json`
   - 包含店铺的预测报告数据

如果数据文件不存在，API会使用示例数据，但功能会受限。

## 🧪 测试

### 运行测试脚本

```bash
# 确保API服务正在运行
python api/test_api.py
```

### 手动测试

```bash
# 健康检查
curl http://localhost:8000/health

# 获取所有店铺
curl http://localhost:8000/api/stores

# 获取特定店铺
curl http://localhost:8000/api/stores/330155

# 搜索店铺
curl "http://localhost:8000/api/stores/search?q=蒲田"
```

## 📖 文档

- **[DEPLOYMENT.md](DEPLOYMENT.md)** - 详细的部署指南，包括Docker、生产环境配置等
- **[FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md)** - 前端对接文档，包含React/Vue示例代码
- **[HANDOVER_CHECKLIST.md](HANDOVER_CHECKLIST.md)** - 交付清单，列出所有需要检查的项目

## 🐳 Docker部署

### 使用Docker Compose（推荐）

```bash
cd api
docker-compose up -d
```

### 使用Dockerfile

```bash
# 构建镜像
docker build -t sales-prediction-api -f api/Dockerfile .

# 运行容器
docker run -p 8000:8000 sales-prediction-api
```

## 🔍 API接口示例

### 获取店铺列表

```bash
curl http://localhost:8000/api/stores
```

响应：
```json
[
  {
    "storeId": "330155",
    "storeName": "山陽下市店",
    "latitude": 35.556538,
    "longitude": 139.651388,
    "address": null,
    "prefecture": null,
    "city": null
  }
]
```

### 获取预测报告

```bash
curl http://localhost:8000/api/prediction/330155
```

响应：
```json
{
  "shop_id": "330155",
  "shop_name": "山陽下市店",
  "train_metrics": {
    "count": 23,
    "qwk": 0.678,
    "accuracy": 0.4348,
    "mae": 0.0,
    "mape": 0.0,
    "wmape": 0.0
  },
  "predict_initial_metrics": {...},
  "predict_reflection_metrics": {...},
  "train_results": [...],
  "predict_results_initial": [...],
  "predict_results_with_reflection": [...],
  "predict_results_with_sales": [...]
}
```


详见 [HANDOVER_CHECKLIST.md](HANDOVER_CHECKLIST.md)

## 🛠️ 开发说明

### 添加新接口

1. 在 `models.py` 中定义请求/响应模型
2. 在 `services.py` 中实现业务逻辑
3. 在 `main.py` 中添加路由端点

### 错误处理

API使用标准HTTP状态码：

- `200` - 请求成功
- `400` - 请求参数错误
- `404` - 资源不存在
- `500` - 服务器内部错误

## 📞 技术支持

### 常见问题

**Q: 端口被占用怎么办？**
```bash
lsof -i :8000
kill -9 <PID>
```

**Q: 依赖安装失败？**
```bash
pip install --upgrade pip
pip install -r requirements.txt --no-cache-dir
```

**Q: 数据文件找不到？**
- 检查项目目录结构
- 访问 `/health` 接口查看路径状态
- 查看 `config.py` 中的路径配置

### 获取帮助

- 查看API文档: http://localhost:8000/docs
- 查看健康状态: http://localhost:8000/health
- 运行测试脚本: `python api/test_api.py`