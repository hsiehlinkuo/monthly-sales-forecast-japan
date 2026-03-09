# API 部署指南

## 交付前检查清单

### 1. 数据准备

确保以下数据文件存在：

- [ ] `data/raw/traffic/matched_with_meshdata_results.csv` - 店铺信息和人流数据
- [ ] `results/predictions/{store_id}_annual_report.json` - 预测报告文件

### 2. 环境配置

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
cd api
pip install -r requirements.txt
```

### 3. 配置文件

复制并编辑环境变量文件：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
LOG_LEVEL=INFO
```

### 4. 启动服务

```bash
# 开发模式（自动重载）
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# 生产模式
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 5. 验证部署

访问以下URL验证服务：

- API文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health
- 根路径: http://localhost:8000/

### 6. 测试接口

```bash
# 运行测试脚本
python api/test_api.py
```

## 生产环境部署

### 使用 Docker（推荐）

创建 `Dockerfile`:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# 安装依赖
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制代码
COPY api/ ./api/
COPY data/ ./data/
COPY results/ ./results/

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

构建和运行：

```bash
docker build -t sales-prediction-api .
docker run -p 8000:8000 sales-prediction-api
```

### 使用 Gunicorn + Uvicorn

```bash
pip install gunicorn

gunicorn api.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

### 使用 Nginx 反向代理

Nginx 配置示例：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 性能优化建议

### 1. 数据缓存

考虑添加Redis缓存来缓存店铺信息和预测报告：

```python
import redis
from functools import lru_cache

# 使用内存缓存
@lru_cache(maxsize=100)
def get_store_by_id_cached(store_id: str):
    return get_store_by_id(store_id)
```

### 2. 数据库集成

对于生产环境，建议将数据迁移到数据库：

- PostgreSQL（推荐）
- MySQL
- MongoDB

### 3. 异步处理

对于耗时操作，使用后台任务：

```python
from fastapi import BackgroundTasks

@app.post("/api/prediction/batch")
async def batch_prediction(request: BatchPredictionRequest, background_tasks: BackgroundTasks):
    # 异步处理批量预测
    background_tasks.add_task(process_batch, request.storeIds)
    return {"status": "processing", "task_id": "xxx"}
```

## 监控和日志

### 1. 日志配置

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('api.log'),
        logging.StreamHandler()
    ]
)
```

### 2. 性能监控

推荐使用：

- Prometheus + Grafana
- New Relic
- DataDog

## 安全建议

### 1. 添加认证

```python
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.get("/api/stores")
async def list_stores(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # 验证token
    verify_token(credentials.credentials)
    return get_all_stores()
```

### 2. 限流

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.get("/api/stores")
@limiter.limit("100/minute")
async def list_stores(request: Request):
    return get_all_stores()
```

### 3. HTTPS

生产环境必须使用HTTPS，可以使用：

- Let's Encrypt（免费SSL证书）
- Cloudflare
- AWS Certificate Manager

## 故障排查

### 常见问题

1. **端口被占用**
   ```bash
   lsof -i :8000
   kill -9 <PID>
   ```

2. **数据文件找不到**
   - 检查路径配置
   - 确认文件权限
   - 查看 `/health` 接口的路径状态

3. **CORS错误**
   - 检查 `CORS_ORIGINS` 配置
   - 确认前端域名在允许列表中

4. **内存不足**
   - 减少worker数量
   - 增加服务器内存
   - 优化数据加载逻辑

## 联系支持

如有问题，请联系开发团队。
