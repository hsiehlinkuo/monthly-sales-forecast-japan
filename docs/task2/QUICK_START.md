# 新店铺预测系统 - 快速运行指南

## 一、启动API服务

### 方法1：使用启动脚本（推荐）

```bash
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3

# 启动API服务
./start_api.sh
```

### 方法2：手动启动

```bash
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3

# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m uvicorn new_store_prediction.main:app --reload --host 0.0.0.0 --port 8000
```

### 访问地址

- **API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health
- **预测接口**: http://localhost:8000/predict-store

## 二、测试API

### 方法1：使用测试脚本

```bash
# 在新终端窗口运行
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3

python scripts/test_prediction_api.py
```

### 方法2：使用curl命令

```bash
curl -X POST "http://localhost:8000/predict-store" \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 35.6812,
    "longitude": 139.7671,
    "characteristics": {
      "population": 51119667,
      "storeLocation": "Station Front",
      "storeType": "Building",
      "complexFacilities": "Yes",
      "parkingAvailable": "No",
      "storefrontArea": 120,
      "rent": 8000
    },
    "poiCounts": {
      "office": 409,
      "industrialLogistics": 520,
      "educationCulture": 154,
      "tourism": 64,
      "retailDining": 848
    }
  }'
```

### 方法3：使用Python requests

```python
import requests
import json

url = "http://localhost:8000/predict-store"

data = {
    "latitude": 35.6812,
    "longitude": 139.7671,
    "characteristics": {
        "population": 51119667,
        "storeLocation": "Station Front",
        "storeType": "Building",
        "complexFacilities": "Yes",
        "parkingAvailable": "No",
        "storefrontArea": 120,
        "rent": 8000
    },
    "poiCounts": {
        "office": 409,
        "industrialLogistics": 520,
        "educationCulture": 154,
        "tourism": 64,
        "retailDining": 848
    }
}

response = requests.post(url, json=data)
print(json.dumps(response.json(), indent=2, ensure_ascii=False))
```

## 三、前置条件检查

### 1. 环境变量配置

创建 `.env` 文件：

```bash
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3

# 复制示例配置
cp .env.example .env

# 编辑配置
nano .env
```

`.env` 文件内容：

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

### 2. 数据文件检查

确保以下文件存在：

```bash
# 检查数据文件
ls -lh data/TotalStoreDataTable.xlsx

# 检查FAISS索引（如果已构建）
ls -lh vector_db/faiss_index.faiss
ls -lh vector_db/store_metadata.csv

# 检查卫星图（如果已下载）
ls -lh satellite_images/
```

### 3. 依赖安装

```bash
# 安装所有依赖
pip install -r requirements.txt

# 关键依赖
pip install fastapi uvicorn pydantic
pip install torch torchvision transformers
pip install faiss-cpu
pip install openai requests pillow
pip install pandas numpy openpyxl
```

## 四、构建FAISS索引（首次运行）

如果 `vector_db/` 目录不存在，需要先构建FAISS索引：

```bash
# 运行索引构建脚本
python scripts/build_faiss_index.py
```

这将：
1. 读取 `data/TotalStoreDataTable.xlsx`
2. 下载所有店铺的卫星图
3. 使用SatCLIP提取特征
4. 构建FAISS索引
5. 保存到 `vector_db/`

**注意**：首次构建可能需要30-60分钟（354个店铺）

## 五、完整运行流程

### 终端1：启动API服务

```bash
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3
./start_api.sh
```

输出示例：
```
==========================================
店铺定位与销量预测系统 API - 启动
==========================================

1. 检查Python环境...
✓ Python 3.12.0

2. 检查依赖...
✓ FastAPI已安装

3. 检查数据文件...
✓ 数据文件存在

==========================================
启动服务...
==========================================

访问地址：
  - API文档: http://localhost:8000/docs
  - 健康检查: http://localhost:8000/health

按 Ctrl+C 停止服务

INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### 终端2：测试API

```bash
cd /Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3
python scripts/test_prediction_api.py
```

输出示例：
```
新店铺预测API测试
============================================================
健康检查:
{
  "status": "healthy",
  "faiss_loaded": true
}

发送预测请求...
请求数据: {
  "latitude": 35.6812,
  "longitude": 139.7671,
  ...
}

找到 43 个候选店铺（店舗立地: 駅前）
正在加载SatCLIP模型（针对卫星图像优化）...
SatCLIP模型加载成功

预测结果:
============================================================
新店铺ID: NS_20260311143025

Top1预测: ¥5,800,000
Top2平均: ¥5,850,000
Top3平均: ¥5,633,333
Top4平均: ¥5,625,000
Top5平均: ¥5,600,000

相似店铺:
1. 仙台駅東口店 - 销量: ¥5,618,357 - 相似度: 0.92
2. 東京駅前店 - 销量: ¥6,257,074 - 相似度: 0.88
3. 新宿駅前店 - 销量: ¥3,935,399 - 相似度: 0.85
4. 渋谷駅前店 - 销量: ¥5,428,636 - 相似度: 0.83
5. 池袋駅前店 - 销量: ¥5,447,116 - 相似度: 0.81

预测理由:
[Rank 1] Based on 仙台駅東口店: The new store location shows...
============================================================
```

## 六、常见问题

### 1. 端口被占用

```bash
# 查看8000端口占用
lsof -i :8000

# 杀死占用进程
kill -9 <PID>

# 或使用其他端口
python -m uvicorn new_store_prediction.main:app --port 8001
```

### 2. FAISS索引未找到

```bash
# 检查索引文件
ls vector_db/

# 如果不存在，运行构建脚本
python scripts/build_faiss_index.py
```

### 3. SatCLIP模型下载失败

```bash
# 手动下载模型
python -c "from transformers import CLIPModel, CLIPProcessor; \
  CLIPModel.from_pretrained('microsoft/satclip-vit-base-patch32'); \
  CLIPProcessor.from_pretrained('microsoft/satclip-vit-base-patch32')"
```

### 4. 内存不足

```bash
# 使用CPU版本的FAISS
pip install faiss-cpu

# 或减少batch_size
# 在clip_service.py中修改batch_size参数
```

## 七、停止服务

在运行API的终端按 `Ctrl+C`：

```
^C
INFO:     Shutting down
INFO:     Finished server process
```

## 八、日志查看

```bash
# 查看实时日志
tail -f logs/api.log

# 查看错误日志
grep ERROR logs/api.log
```

## 九、性能监控

```bash
# 查看API响应时间
curl -w "@curl-format.txt" -o /dev/null -s "http://localhost:8000/health"

# 查看系统资源
top -pid $(pgrep -f uvicorn)
```

## 十、相关文档

- [API字段说明](API_FIELDS_GUIDE.md)
- [前端集成指南](FRONTEND_INTEGRATION.md)
- [FAISS工作流程](FAISS_WORKFLOW.md)
- [SatCLIP迁移说明](SATCLIP_MIGRATION.md)
- [候选店铺筛选](CANDIDATE_STORE_FILTERING.md)
