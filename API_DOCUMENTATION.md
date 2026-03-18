# 店铺销量预测系统 API 文档

## 基础信息

- **Base URL**: `http://localhost:8000`
- **版本**: v2.0.0
- **协议**: HTTP/HTTPS
- **数据格式**: JSON

## 任务1：月度销量预测

### 1.1 获取所有店铺列表

```
GET /api/v1/monthly/stores
```

**响应示例**:
```json
[
  {
    "storeId": "271122",
    "storeName": "島之内店",
    "latitude": 34.6717565,
    "longitude": 135.5092977,
    "address": null,
    "prefecture": null,
    "city": null
  }
]
```

### 1.2 搜索店铺

```
GET /api/v1/monthly/stores/search?q={关键词}
```

**参数**:
- `q` (必填): 搜索关键词，最少1个字符

**响应**: 同店铺列表格式

### 1.3 获取单个店铺信息

```
GET /api/v1/monthly/stores/{store_id}
```

**响应**: 单个店铺对象

### 1.4 获取预测报告

```
GET /api/v1/monthly/prediction/{store_id}
```

**说明**: 
- 如果报告已存在，直接返回
- 如果不存在，自动生成（需要5-15分钟）
- 如果正在生成中，返回状态信息

**响应示例**:
```json
{
  "shop_id": "271122",
  "shop_name": "島之内店",
  "train_metrics": {
    "count": 24,
    "qwk": 0.85,
    "accuracy": 0.75,
    "mae": 0.5,
    "mape": 15.2,
    "wmape": 12.8
  },
  "predict_initial_metrics": { ... },
  "predict_reflection_metrics": { ... },
  "train_results": [ ... ],
  "predict_results_initial": [ ... ],
  "predict_results_with_reflection": [ ... ],
  "predict_results_with_sales": [
    {
      "month": "202204",
      "next_month": "202205",
      "predicted_level": 3,
      "actual_level": 3,
      "predicted_sales": 12500000.0,
      "actual_sales": 12800000.0,
      "actual_sales_from_level": 12800000.0
    }
  ]
}
```

### 1.5 批量获取预测报告

```
POST /api/v1/monthly/prediction/batch
```

**请求体**:
```json
{
  "storeIds": ["271122", "274081", "281092"]
}
```

**响应**: 预测报告数组

### 1.6 触发预测报告生成（异步）

```
POST /api/v1/monthly/prediction/{store_id}/generate
```

**说明**: 立即返回，后台生成报告

**响应示例**:
```json
{
  "message": "预测报告生成任务已启动，请稍后查询结果",
  "store_id": "271122",
  "status": "generating",
  "has_reflections": true,
  "estimated_time": "5-10分钟"
}
```

### 1.7 检查预测报告状态

```
GET /api/v1/monthly/prediction/{store_id}/status
```

**响应示例**:
```json
{
  "store_id": "271122",
  "status": "exists",  // exists | generating | not_found
  "message": "预测报告已存在"
}
```

### 1.8 实时预测（同步）

```
POST /api/v1/monthly/prediction/{store_id}/predict-now?skip_train=true
```

**参数**:
- `skip_train` (可选): 是否跳过训练阶段，默认true

**说明**: 
- 直接调用预测工作流，不保存文件
- 可能需要几分钟才返回结果
- 适用于需要即时预测的场景

**响应示例**:
```json
{
  "store_id": "271122",
  "status": "success",
  "message": "预测完成",
  "evaluation": { ... }
}
```

### 1.9 Task1 运行总览（治理聚合）

```
GET /api/v1/monthly/runs/overview?scan_limit=100&shop_id=330155
```

**说明**:
- 返回聚合视角的治理数据：运行状态分布、最新失败阶段、关键阶段耗时
- `scan_limit` 表示最多扫描最近多少个 run 参与统计
- 可选 `shop_id` 过滤

**响应示例**:
```json
{
  "scan_limit": 100,
  "shop_id_filter": "330155",
  "total_runs": 8,
  "status_counts": {
    "completed": 6,
    "running": 1,
    "failed": 1,
    "unknown": 0
  },
  "latest_run": { "run_id": "task1_20260318_151000_ab12cd34" },
  "latest_failed_run": {
    "run_id": "task1_20260318_145500_ef56ab78",
    "failed_stage": "train_predict",
    "failed_error": "llm timeout"
  },
  "key_stage_metrics": {
    "train_predict": { "samples": 8, "avg_sec": 1.92, "p95_sec": 3.11, "max_sec": 3.11 }
  },
  "active_prediction_jobs": []
}
```

### 1.10 Task1 单页看板数据（治理聚合）

```
GET /api/v1/monthly/runs/dashboard?scan_limit=200&recent_limit=20&shop_id=330155
```

**说明**:
- 返回用于前端单页展示的数据结构：`overview + timeline + failure_summary`
- `timeline` 默认返回最近 `recent_limit` 次运行
- `failure_summary` 返回最近失败运行摘要（含失败阶段与错误）

### 1.11 查看 Task1 运行记录（治理）

```
GET /api/v1/monthly/runs?limit=20&offset=0&shop_id=330155
```

**说明**:
- 返回并行执行器生成的 `run_id` 列表
- 可按 `shop_id` 过滤

**响应示例**:
```json
{
  "total": 1,
  "limit": 20,
  "offset": 0,
  "runs": [
    {
      "run_id": "task1_20260318_151000_ab12cd34",
      "created_at": "2026-03-18T15:10:00",
      "updated_at": "2026-03-18T15:10:21",
      "shop_id": "330155",
      "shop_name": "蒲田店",
      "mode": "parallel",
      "status": "completed",
      "stage_count": 9,
      "completed_stage_count": 9
    }
  ]
}
```

### 1.12 查看运行快照（manifest / progress / events / checkpoints）

```
GET /api/v1/monthly/runs/{run_id}/manifest
GET /api/v1/monthly/runs/{run_id}/progress
GET /api/v1/monthly/runs/{run_id}/events?limit=200&offset=0
GET /api/v1/monthly/runs/{run_id}/checkpoints
GET /api/v1/monthly/runs/{run_id}/checkpoints/{stage}
```

**用途**:
- `manifest`: 运行参数、模型与代码版本快照
- `progress`: 各阶段状态与耗时
- `events`: 结构化事件流（可用于排障）
- `checkpoints`: 可恢复断点列表
- `checkpoints/{stage}`: 指定阶段状态快照

---

## 任务2：新店铺预测

### 2.1 新店铺销量预测

```
POST /api/v1/newstore/predict
```

**请求体**:
```json
{
  "latitude": 35.6812,
  "longitude": 139.7671,
  "characteristics": {
    "population": 50000,
    "storeLocation": "商业",
    "storeType": "1",
    "complexFacilities": "有",
    "parkingAvailable": "有",
    "storefrontArea": 150.5,
    "rent": 500000
  },
  "poiCounts": {
    "office": 10,
    "industrialLogistics": 5,
    "educationCulture": 8,
    "tourism": 3,
    "retailDining": 20
  }
}
```

**字段说明**:

| 字段 | 类型 | 说明 | 可选值 |
|------|------|------|--------|
| latitude | float | 纬度 | - |
| longitude | float | 经度 | - |
| population | int | 人口数量 | - |
| storeLocation | string | 店铺位置 | 住宅/商业/郊外/车站前 |
| storeType | string | 店铺类型 | 1=建筑内/2=路边 |
| complexFacilities | string | 复合设施 | 有/无 |
| parkingAvailable | string | 停车场 | 有/无 |
| storefrontArea | float | 店面面积（㎡） | - |
| rent | float | 房租（日元） | - |
| office | int | 办公POI数量 | - |
| industrialLogistics | int | 工业物流POI数量 | - |
| educationCulture | int | 教育文化POI数量 | - |
| tourism | int | 旅游POI数量 | - |
| retailDining | int | 零售餐饮POI数量 | - |

**响应示例**:
```json
{
  "new_store_id": "NS_20260313213821",
  "top1_prediction": 15000000.0,
  "top2_avg": 14500000.0,
  "top3_avg": 14200000.0,
  "top4_avg": 13800000.0,
  "top5_avg": 13500000.0,
  "similar_stores": [
    {
      "store_id": "271122",
      "store_name": "島之内店",
      "similarity_score": 0.95,
      "avg_sales": 15000000.0,
      "satellite_image_path": "data/satellite_images/271122.png",
      "predicted_sales": 15000000.0,
      "population": 50000,
      "store_location": "商业",
      "store_type": "1",
      "complex_facilities": "有",
      "parking": "有",
      "storefront_area": 150.0,
      "rent": 500000.0,
      "poi_office": 10,
      "poi_industrial": 5,
      "poi_education": 8,
      "poi_retail": 20,
      "poi_tourism": 3
    }
  ],
  "reasoning": "综合推理过程..."
}
```

**预测流程**:
1. 下载指定位置的卫星图
2. 使用SatCLIP提取图像特征
3. FAISS检索Top5相似店铺（相同店舗立地）
4. LLM多轮预测
5. 返回预测结果

### 2.2 获取预测结果

```
GET /api/v1/newstore/predictions/{store_id}
```

**说明**: 获取已保存的预测结果

**响应**: 完整的预测结果JSON

### 2.3 获取预测结果列表

```
GET /api/v1/newstore/predictions?limit=10&offset=0
```

**参数**:
- `limit` (可选): 返回数量，默认10，范围1-100
- `offset` (可选): 偏移量，默认0

**注意**: 
- 参数必须提供值，如 `?limit=10&offset=0`
- 不要使用空参数如 `?limit&offset`（会导致422错误）
- 可以完全省略参数使用默认值

**响应示例**:
```json
{
  "total": 25,
  "limit": 10,
  "offset": 0,
  "predictions": [
    {
      "store_id": "NS_20260313213821",
      "prediction_time": "2026-03-13T21:38:21",
      "top1_prediction": 15000000.0,
      "location": {
        "latitude": 35.6812,
        "longitude": 139.7671
      },
      "store_location": "商业"
    }
  ]
}
```

### 2.4 健康检查

```
GET /api/v1/newstore/health
```

**响应示例**:
```json
{
  "status": "healthy",
  "faiss_loaded": true,
  "faiss_index_size": 102,
  "service_initialized": true,
  "warmup": {
    "state": "succeeded",
    "attempts": 1,
    "error": null,
    "started_at": "2026-03-18T15:10:00",
    "finished_at": "2026-03-18T15:10:04",
    "service_initialized": true
  },
  "latest_prediction_metrics": {
    "status": "success",
    "total_ms": 2310.5,
    "stage_ms": {
      "download_satellite": 512.3,
      "image_embedding": 240.7,
      "faiss_search": 35.6,
      "llm_predict": 1360.2
    }
  }
}
```

### 2.5 运行时状态（观测）

```
GET /api/v1/newstore/runtime
```

**说明**: 返回 Task2 的运行时快照（是否已初始化、预热状态、最近一次预测阶段耗时）。

### 2.6 手动预热（可选）

```
POST /api/v1/newstore/warmup?force=false
```

**说明**:
- `force=false`：已预热成功时不会重复触发
- `force=true`：强制再次触发后台预热

---

## 错误响应

所有接口在出错时返回标准错误格式：

```json
{
  "detail": "错误描述信息"
}
```

**常见HTTP状态码**:
- `200`: 成功
- `400`: 请求参数错误
- `404`: 资源不存在
- `500`: 服务器内部错误
- `503`: 服务不可用

---

## 环境变量配置

运行API需要配置以下环境变量（`.env`文件）：

```bash
# OpenAI配置
OPENAI_API_KEY=your_api_key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Mapbox配置（任务2需要）
MAPBOX_TOKEN=your_mapbox_token

# FAISS索引路径（任务2需要）
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv
```

---

## 启动服务

```bash
# 安装依赖
pip install -r requirements.txt

# 启动API服务
python -m api.main

# 或使用uvicorn
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

服务启动后访问：
- API文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health
