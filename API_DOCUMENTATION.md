# 店铺销量预测系统 API 文档

## 📋 目录

- [基本信息](#基本信息)
- [快速开始](#快速开始)
- [认证方式](#认证方式)
- [任务1：月度销量预测 API](#任务1月度销量预测-api)
- [任务2：新店铺预测 API](#任务2新店铺预测-api)
- [错误处理](#错误处理)
- [数据模型](#数据模型)

---

## 基本信息

### 服务信息
- **服务名称**: 店铺销量预测系统
- **版本**: 2.0.0
- **基础URL**: `http://localhost:8000`
- **API前缀**: `/api/v1`
- **文档地址**: `http://localhost:8000/docs` (Swagger UI)
- **备用文档**: `http://localhost:8000/redoc` (ReDoc)

### 技术栈
- **框架**: FastAPI
- **Python版本**: 3.8+
- **数据验证**: Pydantic
- **异步支持**: ✅

---

## 快速开始

### 1. 启动服务

```bash
# 方式1：使用启动脚本（推荐）
./start_api_extended_timeout.sh

# 方式2：直接启动
cd api
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. 验证服务状态

```bash
# 检查服务是否运行
curl http://localhost:8000/

# 检查健康状态
curl http://localhost:8000/health
```


### 3. 环境变量配置

创建 `.env` 文件：

```bash
# ============================================
# LLM API 配置（任务1和任务2共用）
# ============================================
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.gptsapi.net/v1

# 任务1专用配置（可选，不设置则使用 OPENAI_API_KEY）
LLM_API_KEY=your_openai_api_key_here  # 与 OPENAI_API_KEY 相同即可
LLM_BASE_URL=https://api.gptsapi.net/v1
LLM_MODEL=deepseek-chat

# ============================================
# 任务2：新店铺预测专用配置
# ============================================
MAPBOX_TOKEN=your_mapbox_token_here

# 向量数据库路径
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv

# ============================================
# API 服务配置
# ============================================
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=*
```

**配置说明**：
- **统一使用 OpenAI API**：两个任务现在都使用同一个 OpenAI API Key
- **LLM_API_KEY**：任务1会优先使用此配置，如未设置则回退到 OPENAI_API_KEY
- **推荐配置**：将 `LLM_API_KEY` 和 `OPENAI_API_KEY` 设置为相同的值
- **MAPBOX_TOKEN**：仅任务2需要，用于下载卫星图像

---

## 认证方式

当前版本不需要认证，所有接口均为公开访问。

---

## 任务1：月度销量预测 API

### 基础路径
所有任务1接口的基础路径为：`/api/v1/monthly`

---

### 1.1 获取所有店铺列表

获取系统中所有可用的店铺信息。

**接口地址**
```
GET /api/v1/monthly/stores
```

**请求参数**
无

**响应示例**
```json
[
  {
    "storeId": "330155",
    "storeName": "山陽下市店",
    "latitude": 35.556538,
    "longitude": 139.651388,
    "address": "东京都大田区蒲田5-XX-XX",
    "prefecture": "东京都",
    "city": "大田区"
  },
  {
    "storeId": "271122",
    "storeName": "布施駅前店",
    "latitude": 34.6643761,
    "longitude": 135.5593888,
    "address": "大阪府东大阪市XX町X-X-X",
    "prefecture": "大阪府",
    "city": "东大阪市"
  }
]
```

**字段说明**
| 字段 | 类型 | 说明 |
|------|------|------|
| storeId | string | 店铺唯一标识符 |
| storeName | string | 店铺名称 |
| latitude | number | 纬度 |
| longitude | number | 经度 |
| address | string | 详细地址（可选） |
| prefecture | string | 都道府县（可选） |
| city | string | 城市（可选） |


---

### 1.2 搜索店铺

根据关键词搜索店铺（支持店铺ID、名称、地址、城市搜索）。

**接口地址**
```
GET /api/v1/monthly/stores/search?q={keyword}
```

**请求参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| q | string | 是 | 搜索关键词（最少1个字符） |

**请求示例**
```bash
curl "http://localhost:8000/api/v1/monthly/stores/search?q=布施"
```

**响应示例**
```json
[
  {
    "storeId": "271122",
    "storeName": "布施駅前店",
    "latitude": 34.6643761,
    "longitude": 135.5593888,
    "address": "大阪府东大阪市XX町X-X-X",
    "prefecture": "大阪府",
    "city": "东大阪市"
  }
]
```

---

### 1.3 获取单个店铺信息

根据店铺ID获取详细信息。

**接口地址**
```
GET /api/v1/monthly/stores/{store_id}
```

**路径参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| store_id | string | 是 | 店铺ID |

**请求示例**
```bash
curl http://localhost:8000/api/v1/monthly/stores/330155
```

**响应示例**
```json
{
  "storeId": "330155",
  "storeName": "山陽下市店",
  "latitude": 35.556538,
  "longitude": 139.651388,
  "address": "东京都大田区蒲田5-XX-XX",
  "prefecture": "东京都",
  "city": "大田区"
}
```

**错误响应**
```json
{
  "detail": "店铺 999999 不存在"
}
```
HTTP状态码：404


---

### 1.4 获取预测报告

获取指定店铺的完整预测报告（包含训练结果、预测结果、指标等）。

**接口地址**
```
GET /api/v1/monthly/prediction/{store_id}
```

**路径参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| store_id | string | 是 | 店铺ID |

**请求示例**
```bash
curl http://localhost:8000/api/v1/monthly/prediction/330155
```

**响应示例**
```json
{
  "shop_id": "330155",
  "shop_name": "山陽下市店",
  "train_metrics": {
    "count": 24,
    "qwk": 0.8523,
    "accuracy": 0.7916,
    "mae": 0.4583,
    "mape": 0.1234,
    "wmape": 0.1156
  },
  "predict_initial_metrics": {
    "count": 10,
    "qwk": 0.7845,
    "accuracy": 0.7000,
    "mae": 0.5000,
    "mape": 0.1456,
    "wmape": 0.1389
  },
  "predict_reflection_metrics": {
    "count": 10,
    "qwk": 0.8234,
    "accuracy": 0.8000,
    "mae": 0.3500,
    "mape": 0.1123,
    "wmape": 0.1067
  },
  "train_results": [
    {
      "month": "202204",
      "next_month": "202205",
      "predicted_level": 3,
      "actual_level": 3,
      "error": 0,
      "is_correct": true
    }
  ],
  "predict_results_initial": [
    {
      "month": "202410",
      "next_month": "202411",
      "predicted_level": 4,
      "reasoning": [
        "历史数据显示该店铺在11月通常表现良好",
        "周边商圈活跃度较高"
      ],
      "actual_level": 4
    }
  ],
  "predict_results_with_reflection": [
    {
      "month": "202410",
      "next_month": "202411",
      "predicted_level": 4,
      "reasoning": [
        "经过反思调整后的预测理由"
      ],
      "actual_level": 4,
      "raw_response": {
        "next_month": "202411",
        "sales_level_in_the_next_month": 4,
        "reasoning_of_the_sales_in_the_next_month": ["详细推理"],
        "raw_response": "原始LLM响应",
        "parse_error": false
      }
    }
  ],
  "predict_results_with_sales": [
    {
      "month": "202410",
      "next_month": "202411",
      "predicted_level": 4,
      "actual_level": 4,
      "predicted_sales": 18500.50,
      "actual_sales": 19200.00,
      "actual_sales_from_level": 19000.00
    }
  ]
}
```


**字段说明**

**指标对象 (Metrics)**
| 字段 | 类型 | 说明 |
|------|------|------|
| count | integer | 样本数量 |
| qwk | number | 二次加权Kappa系数（0-1，越高越好） |
| accuracy | number | 准确率（0-1） |
| mae | number | 平均绝对误差 |
| mape | number | 平均绝对百分比误差 |
| wmape | number | 加权平均绝对百分比误差 |

**训练结果 (TrainResult)**
| 字段 | 类型 | 说明 |
|------|------|------|
| month | string | 当前月份（YYYYMM格式） |
| next_month | string | 下一月份 |
| predicted_level | integer | 预测等级（1-5） |
| actual_level | integer | 实际等级 |
| error | integer | 误差值 |
| is_correct | boolean | 预测是否正确 |

**行为说明**
- 如果报告已存在，直接返回
- 如果报告不存在，自动生成（可能需要5-15分钟）
- 如果正在生成中，返回状态信息

---

### 1.5 批量获取预测报告

批量获取多个店铺的预测报告。

**接口地址**
```
POST /api/v1/monthly/prediction/batch
```

**请求体**
```json
{
  "storeIds": ["330155", "271122", "281092"]
}
```

**请求参数**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| storeIds | array[string] | 是 | 店铺ID数组（至少1个） |

**请求示例**
```bash
curl -X POST http://localhost:8000/api/v1/monthly/prediction/batch \
  -H "Content-Type: application/json" \
  -d '{"storeIds": ["330155", "271122"]}'
```

**响应示例**
```json
[
  {
    "shop_id": "330155",
    "shop_name": "山陽下市店",
    "train_metrics": { ... },
    "predict_initial_metrics": { ... },
    "predict_reflection_metrics": { ... },
    "train_results": [ ... ],
    "predict_results_initial": [ ... ],
    "predict_results_with_reflection": [ ... ],
    "predict_results_with_sales": [ ... ]
  },
  {
    "shop_id": "271122",
    "shop_name": "布施駅前店",
    ...
  }
]
```

**注意事项**
- 如果某个店铺的报告不存在，会自动生成
- 批量生成可能需要较长时间
- 建议先使用"触发生成"接口，再轮询状态


---

### 1.6 触发预测报告生成（异步）

主动触发预测报告生成，后台异步执行，立即返回。

**接口地址**
```
POST /api/v1/monthly/prediction/{store_id}/generate
```

**路径参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| store_id | string | 是 | 店铺ID |

**请求示例**
```bash
curl -X POST http://localhost:8000/api/v1/monthly/prediction/330155/generate
```

**响应示例（已存在）**
```json
{
  "message": "预测报告已存在",
  "store_id": "330155",
  "status": "exists"
}
```

**响应示例（开始生成）**
```json
{
  "message": "预测报告生成任务已启动，请稍后查询结果",
  "store_id": "330155",
  "status": "generating",
  "has_reflections": true,
  "estimated_time": "5-10分钟"
}
```

**字段说明**
| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | exists（已存在）/ generating（生成中） |
| has_reflections | boolean | 是否有历史反思记录（影响生成时间） |
| estimated_time | string | 预计完成时间 |

**使用建议**
1. 调用此接口触发生成
2. 使用"检查状态"接口轮询进度
3. 状态变为"exists"后，调用"获取预测报告"接口

---

### 1.7 检查预测报告状态

检查预测报告的生成状态。

**接口地址**
```
GET /api/v1/monthly/prediction/{store_id}/status
```

**路径参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| store_id | string | 是 | 店铺ID |

**请求示例**
```bash
curl http://localhost:8000/api/v1/monthly/prediction/330155/status
```

**响应示例（已存在）**
```json
{
  "store_id": "330155",
  "status": "exists",
  "message": "预测报告已存在"
}
```

**响应示例（生成中）**
```json
{
  "store_id": "330155",
  "status": "generating",
  "message": "预测报告正在生成中",
  "elapsed_seconds": 180
}
```

**响应示例（不存在）**
```json
{
  "store_id": "330155",
  "status": "not_found",
  "message": "预测报告不存在"
}
```

**状态说明**
| 状态 | 说明 |
|------|------|
| exists | 报告已生成，可以获取 |
| generating | 正在生成中，请等待 |
| not_found | 报告不存在且未在生成 |


---

### 1.8 实时预测（直接调用）

直接调用 LangGraph 工作流进行实时预测，不保存到文件。

**接口地址**
```
POST /api/v1/monthly/prediction/{store_id}/predict-now
```

**路径参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| store_id | string | 是 | 店铺ID |

**查询参数**
| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| skip_train | boolean | 否 | true | 是否跳过训练阶段（使用已有反思记录） |

**请求示例**
```bash
# 跳过训练（快速预测）
curl -X POST "http://localhost:8000/api/v1/monthly/prediction/330155/predict-now?skip_train=true"

# 完整训练+预测
curl -X POST "http://localhost:8000/api/v1/monthly/prediction/330155/predict-now?skip_train=false"
```

**响应示例**
```json
{
  "store_id": "330155",
  "status": "success",
  "message": "预测完成",
  "evaluation": {
    "shop_id": "330155",
    "shop_name": "山陽下市店",
    "train_metrics": { ... },
    "predict_initial_metrics": { ... },
    "predict_reflection_metrics": { ... },
    "train_results": [ ... ],
    "predict_results_initial": [ ... ],
    "predict_results_with_reflection": [ ... ],
    "predict_results_with_sales": [ ... ]
  }
}
```

**注意事项**
- 此接口会阻塞直到预测完成（可能需要几分钟）
- 适用于需要即时结果的场景
- 结果不会保存到文件系统
- 如果任务1模块不可用，返回503错误

---

## 任务2：新店铺预测 API

### 基础路径
所有任务2接口的基础路径为：`/api/v1/newstore`

---

### 2.1 新店铺销量预测

为新店铺位置生成销量预测（基于卫星图像和店铺特征）。

**接口地址**
```
POST /api/v1/newstore/predict
```

**请求体**
```json
{
  "latitude": 35.6762,
  "longitude": 139.6503,
  "characteristics": {
    "population": 50000,
    "storeLocation": "商业",
    "storeType": "1",
    "complexFacilities": "有",
    "parkingAvailable": "有",
    "storefrontArea": 120.5,
    "rent": 500000
  },
  "poiCounts": {
    "office": 150,
    "industrialLogistics": 20,
    "educationCulture": 30,
    "tourism": 10,
    "retailDining": 200
  }
}
```

**请求参数说明**

**主要字段**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| latitude | number | 是 | 纬度 |
| longitude | number | 经度 |
| characteristics | object | 是 | 店铺特征信息 |
| poiCounts | object | 否 | POI统计信息（默认全0） |

**characteristics 对象**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| population | integer | 是 | 周边人口数量 |
| storeLocation | string | 是 | 店铺位置类型：住宅/商业/郊外/车站前 |
| storeType | string | 是 | 店铺类型：1（建筑内）/2（路边） |
| complexFacilities | string | 是 | 是否有复合设施：有/无 |
| parkingAvailable | string | 是 | 是否有停车场：有/无 |
| storefrontArea | number | 是 | 店面销售面积（平方米） |
| rent | number | 是 | 月租金（日元，税前） |

**poiCounts 对象**
| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| office | integer | 否 | 办公场所数量 |
| industrialLogistics | integer | 否 | 工业物流设施数量 |
| educationCulture | integer | 否 | 教育文化设施数量 |
| tourism | integer | 否 | 旅游景点数量 |
| retailDining | integer | 否 | 零售餐饮场所数量 |


**请求示例**
```bash
curl -X POST http://localhost:8000/api/v1/newstore/predict \
  -H "Content-Type: application/json" \
  -d '{
    "latitude": 35.6762,
    "longitude": 139.6503,
    "characteristics": {
      "population": 50000,
      "storeLocation": "商业",
      "storeType": "1",
      "complexFacilities": "有",
      "parkingAvailable": "有",
      "storefrontArea": 120.5,
      "rent": 500000
    },
    "poiCounts": {
      "office": 150,
      "industrialLogistics": 20,
      "educationCulture": 30,
      "tourism": 10,
      "retailDining": 200
    }
  }'
```

**响应示例**
```json
{
  "new_store_id": "new_20260312_143022",
  "top1_prediction": 19500.50,
  "top2_avg": 19250.75,
  "top3_avg": 18900.33,
  "top4_avg": 18750.25,
  "top5_avg": 18600.80,
  "similar_stores": [
    {
      "store_id": "330155",
      "store_name": "山陽下市店",
      "similarity_score": 0.8523,
      "avg_sales": 19000.00,
      "satellite_image_path": "data/satellite_images/330155.jpg",
      "predicted_sales": 19500.50,
      "population": 48000,
      "store_location": "商业",
      "store_type": "1",
      "complex_facilities": "有",
      "parking": "有",
      "storefront_area": 115.0,
      "rent": 480000,
      "poi_office": 140,
      "poi_industrial": 18,
      "poi_education": 28,
      "poi_retail": 195,
      "poi_tourism": 12
    },
    {
      "store_id": "271122",
      "store_name": "布施駅前店",
      "similarity_score": 0.8234,
      "avg_sales": 18500.00,
      "satellite_image_path": "data/satellite_images/271122.jpg",
      "predicted_sales": 19000.00,
      "population": 52000,
      "store_location": "车站前",
      "store_type": "1",
      "complex_facilities": "有",
      "parking": "无",
      "storefront_area": 125.0,
      "rent": 520000,
      "poi_office": 160,
      "poi_industrial": 15,
      "poi_education": 35,
      "poi_retail": 210,
      "poi_tourism": 8
    }
  ],
  "reasoning": "基于Top5相似店铺的综合分析：\n1. 最相似店铺（相似度85.23%）预测销量为19500.50日元\n2. 该位置位于商业区，周边人口密度适中\n3. 具备停车场和复合设施优势\n4. 综合考虑Top2-5店铺的表现，建议采用Top2平均值19250.75日元作为最终预测"
}
```

**响应字段说明**
| 字段 | 类型 | 说明 |
|------|------|------|
| new_store_id | string | 新店铺临时ID |
| top1_prediction | number | 基于最相似店铺的预测销量（日元） |
| top2_avg | number | Top2店铺预测的平均值 |
| top3_avg | number | Top3店铺预测的平均值 |
| top4_avg | number | Top4店铺预测的平均值 |
| top5_avg | number | Top5店铺预测的平均值 |
| similar_stores | array | Top5相似店铺详细信息 |
| reasoning | string | LLM生成的综合推理过程 |

**similar_stores 数组元素**
| 字段 | 类型 | 说明 |
|------|------|------|
| store_id | string | 相似店铺ID |
| store_name | string | 店铺名称 |
| similarity_score | number | 相似度分数（0-1） |
| avg_sales | number | 该店铺的历史平均销量 |
| satellite_image_path | string | 卫星图像路径 |
| predicted_sales | number | LLM基于此店铺的预测值 |
| population | integer | 周边人口 |
| store_location | string | 店铺位置类型 |
| store_type | string | 店铺类型 |
| complex_facilities | string | 复合设施 |
| parking | string | 停车场 |
| storefront_area | number | 店面面积 |
| rent | number | 租金 |
| poi_* | integer | 各类POI数量 |


**预测流程说明**
1. 下载指定位置的卫星图像（Mapbox Satellite API）
2. 使用 SatCLIP 模型提取图像特征（512维向量）
3. 结合 POI 和店铺属性构建完整向量（527维）
4. 在 FAISS 向量数据库中检索 Top5 相似店铺（相同店舗立地）
5. LLM 基于相似店铺的历史数据进行多轮预测
6. 返回综合预测结果

**注意事项**
- 此接口可能需要 30-60 秒完成（包含图像下载、特征提取、LLM推理）
- 需要配置 MAPBOX_TOKEN 和 OPENAI_API_KEY
- FAISS 索引必须预先构建完成
- 相似店铺检索仅限于相同 storeLocation 的店铺

**错误响应示例**
```json
{
  "detail": "预测服务初始化失败: MAPBOX_TOKEN 环境变量未设置"
}
```
HTTP状态码：503

```json
{
  "detail": "预测失败: 无法下载卫星图像"
}
```
HTTP状态码：500

---

### 2.2 获取候选店铺列表

获取指定店舗立地类型的候选店铺列表。

**接口地址**
```
GET /api/v1/newstore/candidate-stores/{store_location}
```

**路径参数**
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| store_location | string | 是 | 店舗立地类型（住宅/商业/郊外/车站前） |

**请求示例**
```bash
curl http://localhost:8000/api/v1/newstore/candidate-stores/商业
```

**响应示例**
```json
{
  "message": "功能开发中",
  "store_location": "商业",
  "note": "需要实现从FAISS元数据中筛选相同店舗立地的店铺"
}
```

**状态**: 🚧 开发中

---

### 2.3 健康检查

检查新店铺预测服务的健康状态。

**接口地址**
```
GET /api/v1/newstore/health
```

**请求示例**
```bash
curl http://localhost:8000/api/v1/newstore/health
```

**响应示例（健康）**
```json
{
  "status": "healthy",
  "faiss_loaded": true,
  "faiss_index_size": 150
}
```

**响应示例（不健康）**
```json
{
  "status": "unhealthy",
  "error": "MAPBOX_TOKEN 环境变量未设置"
}
```

**字段说明**
| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | healthy（健康）/ unhealthy（不健康） |
| faiss_loaded | boolean | FAISS索引是否加载成功 |
| faiss_index_size | integer | FAISS索引中的向量数量 |
| error | string | 错误信息（仅在不健康时） |

---

## 错误处理

### HTTP 状态码

| 状态码 | 说明 | 常见场景 |
|--------|------|----------|
| 200 | 成功 | 请求成功处理 |
| 400 | 请求错误 | 参数验证失败、格式错误 |
| 404 | 资源不存在 | 店铺ID不存在、报告未找到 |
| 500 | 服务器错误 | 预测失败、文件读取错误 |
| 503 | 服务不可用 | 模块未初始化、依赖服务不可用 |

### 错误响应格式

所有错误响应遵循统一格式：

```json
{
  "detail": "错误描述信息"
}
```

### 常见错误示例

**1. 参数验证失败**
```json
{
  "detail": [
    {
      "loc": ["body", "storeIds"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```
HTTP状态码：422

**2. 店铺不存在**
```json
{
  "detail": "店铺 999999 不存在"
}
```
HTTP状态码：404

**3. 预测服务不可用**
```json
{
  "detail": "预测服务初始化失败: MAPBOX_TOKEN 环境变量未设置"
}
```
HTTP状态码：503

**4. 预测失败**
```json
{
  "detail": "预测失败: 无法下载卫星图像"
}
```
HTTP状态码：500


---

## 数据模型

### 任务1 数据模型

#### Store（店铺信息）
```typescript
interface Store {
  storeId: string;        // 店铺ID
  storeName: string;      // 店铺名称
  latitude: number;       // 纬度
  longitude: number;      // 经度
  address?: string;       // 地址（可选）
  prefecture?: string;    // 都道府县（可选）
  city?: string;          // 城市（可选）
}
```

#### Metrics（指标）
```typescript
interface Metrics {
  count: number;      // 样本数量
  qwk: number;        // 二次加权Kappa系数（0-1）
  accuracy: number;   // 准确率（0-1）
  mae: number;        // 平均绝对误差
  mape: number;       // 平均绝对百分比误差
  wmape: number;      // 加权平均绝对百分比误差
}
```

#### TrainResult（训练结果）
```typescript
interface TrainResult {
  month: string;              // 当前月份（YYYYMM）
  next_month: string;         // 下一月份
  predicted_level: number;    // 预测等级（1-5）
  actual_level: number;       // 实际等级
  error: number;              // 误差值
  is_correct: boolean;        // 是否预测正确
}
```

#### PredictResultInitial（初始预测结果）
```typescript
interface PredictResultInitial {
  month: string;              // 当前月份
  next_month: string;         // 预测月份
  predicted_level: number;    // 预测等级
  reasoning: string[];        // 推理过程
  actual_level?: number;      // 实际等级（可选）
}
```

#### RawResponse（原始响应）
```typescript
interface RawResponse {
  next_month?: string;                                    // 下一月份
  sales_level_in_the_next_month?: number;                // 预测等级
  reasoning_of_the_sales_in_the_next_month: string[];   // 推理过程
  raw_response?: string;                                  // 原始响应字符串
  parse_error?: boolean;                                  // 解析错误标志
}
```

#### PredictResultWithReflection（反思预测结果）
```typescript
interface PredictResultWithReflection {
  month: string;
  next_month: string;
  predicted_level: number;
  reasoning: string[];
  actual_level?: number;
  raw_response?: RawResponse;    // 原始响应对象
}
```

#### PredictResultWithSales（销量预测结果）
```typescript
interface PredictResultWithSales {
  month: string;
  next_month: string;
  predicted_level: number;
  actual_level?: number;
  predicted_sales?: number;           // 预测销量（日元）
  actual_sales?: number;              // 实际销量（日元）
  actual_sales_from_level?: number;   // 从等级转换的实际销量
}
```

#### PredictionReport（完整预测报告）
```typescript
interface PredictionReport {
  shop_id: string;
  shop_name: string;
  train_metrics: Metrics;
  predict_initial_metrics: Metrics;
  predict_reflection_metrics: Metrics;
  train_results: TrainResult[];
  predict_results_initial: PredictResultInitial[];
  predict_results_with_reflection: PredictResultWithReflection[];
  predict_results_with_sales: PredictResultWithSales[];
}
```

---

### 任务2 数据模型

#### POICounts（POI统计）
```typescript
interface POICounts {
  office: number;                  // 办公场所数量
  industrialLogistics: number;     // 工业物流设施数量
  educationCulture: number;        // 教育文化设施数量
  tourism: number;                 // 旅游景点数量
  retailDining: number;            // 零售餐饮场所数量
}
```

#### StoreCharacteristics（店铺特征）
```typescript
interface StoreCharacteristics {
  population: number;              // 周边人口数量
  storeLocation: string;           // 店铺位置：住宅/商业/郊外/车站前
  storeType: string;               // 店铺类型：1（建筑内）/2（路边）
  complexFacilities: string;       // 复合设施：有/无
  parkingAvailable: string;        // 停车场：有/无
  storefrontArea: number;          // 店面销售面积（平方米）
  rent: number;                    // 月租金（日元，税前）
}
```

#### NewStoreRequest（新店铺预测请求）
```typescript
interface NewStoreRequest {
  latitude: number;                      // 纬度
  longitude: number;                     // 经度
  characteristics: StoreCharacteristics; // 店铺特征
  poiCounts?: POICounts;                // POI统计（可选）
}
```

#### SimilarStore（相似店铺）
```typescript
interface SimilarStore {
  store_id: string;                // 店铺ID
  store_name: string;              // 店铺名称
  similarity_score: number;        // 相似度（0-1）
  avg_sales: number;               // 历史平均销量
  satellite_image_path: string;    // 卫星图像路径
  predicted_sales?: number;        // LLM预测销量
  
  // 详细特征
  population?: number;
  store_location?: string;
  store_type?: string;
  complex_facilities?: string;
  parking?: string;
  storefront_area?: number;
  rent?: number;
  poi_office?: number;
  poi_industrial?: number;
  poi_education?: number;
  poi_retail?: number;
  poi_tourism?: number;
}
```

#### PredictionResult（预测结果）
```typescript
interface PredictionResult {
  new_store_id: string;              // 新店铺临时ID
  top1_prediction: number;           // Top1预测销量
  top2_avg: number;                  // Top2平均销量
  top3_avg: number;                  // Top3平均销量
  top4_avg: number;                  // Top4平均销量
  top5_avg: number;                  // Top5平均销量
  similar_stores: SimilarStore[];    // Top5相似店铺
  reasoning: string;                 // 综合推理过程
}
```

---

## 使用示例

### JavaScript/TypeScript 示例

#### 1. 获取店铺列表
```javascript
async function getStores() {
  const response = await fetch('http://localhost:8000/api/v1/monthly/stores');
  const stores = await response.json();
  console.log('店铺列表:', stores);
  return stores;
}
```

#### 2. 搜索店铺
```javascript
async function searchStores(keyword) {
  const response = await fetch(
    `http://localhost:8000/api/v1/monthly/stores/search?q=${encodeURIComponent(keyword)}`
  );
  const results = await response.json();
  return results;
}
```

#### 3. 获取预测报告
```javascript
async function getPredictionReport(storeId) {
  const response = await fetch(
    `http://localhost:8000/api/v1/monthly/prediction/${storeId}`
  );
  
  if (!response.ok) {
    throw new Error(`获取预测报告失败: ${response.status}`);
  }
  
  const report = await response.json();
  return report;
}
```

#### 4. 触发预测生成并轮询状态
```javascript
async function generateAndWaitForReport(storeId) {
  // 触发生成
  const generateResponse = await fetch(
    `http://localhost:8000/api/v1/monthly/prediction/${storeId}/generate`,
    { method: 'POST' }
  );
  const generateResult = await generateResponse.json();
  
  if (generateResult.status === 'exists') {
    console.log('报告已存在');
    return await getPredictionReport(storeId);
  }
  
  console.log('开始生成报告，预计时间:', generateResult.estimated_time);
  
  // 轮询状态
  while (true) {
    await new Promise(resolve => setTimeout(resolve, 10000)); // 等待10秒
    
    const statusResponse = await fetch(
      `http://localhost:8000/api/v1/monthly/prediction/${storeId}/status`
    );
    const status = await statusResponse.json();
    
    console.log('当前状态:', status.status);
    
    if (status.status === 'exists') {
      console.log('报告生成完成');
      return await getPredictionReport(storeId);
    } else if (status.status === 'generating') {
      console.log(`已等待 ${status.elapsed_seconds} 秒...`);
    } else {
      throw new Error('报告生成失败');
    }
  }
}
```


#### 5. 新店铺预测
```javascript
async function predictNewStore(location) {
  const requestBody = {
    latitude: location.lat,
    longitude: location.lon,
    characteristics: {
      population: 50000,
      storeLocation: "商业",
      storeType: "1",
      complexFacilities: "有",
      parkingAvailable: "有",
      storefrontArea: 120.5,
      rent: 500000
    },
    poiCounts: {
      office: 150,
      industrialLogistics: 20,
      educationCulture: 30,
      tourism: 10,
      retailDining: 200
    }
  };
  
  const response = await fetch(
    'http://localhost:8000/api/v1/newstore/predict',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(requestBody)
    }
  );
  
  if (!response.ok) {
    const error = await response.json();
    throw new Error(`预测失败: ${error.detail}`);
  }
  
  const result = await response.json();
  console.log('预测结果:', result);
  console.log('推荐销量预测:', result.top2_avg);
  
  return result;
}
```

#### 6. 批量获取预测报告
```javascript
async function getBatchPredictions(storeIds) {
  const response = await fetch(
    'http://localhost:8000/api/v1/monthly/prediction/batch',
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ storeIds })
    }
  );
  
  const reports = await response.json();
  return reports;
}

// 使用示例
const reports = await getBatchPredictions(['330155', '271122', '281092']);
```

---

### Python 示例

#### 1. 获取店铺列表
```python
import requests

def get_stores():
    response = requests.get('http://localhost:8000/api/v1/monthly/stores')
    response.raise_for_status()
    return response.json()

stores = get_stores()
print(f"共有 {len(stores)} 个店铺")
```

#### 2. 获取预测报告
```python
def get_prediction_report(store_id):
    url = f'http://localhost:8000/api/v1/monthly/prediction/{store_id}'
    response = requests.get(url)
    response.raise_for_status()
    return response.json()

report = get_prediction_report('330155')
print(f"店铺: {report['shop_name']}")
print(f"训练QWK: {report['train_metrics']['qwk']:.4f}")
print(f"预测QWK: {report['predict_reflection_metrics']['qwk']:.4f}")
```

#### 3. 触发预测生成并等待
```python
import time

def generate_and_wait_for_report(store_id, poll_interval=10):
    # 触发生成
    generate_url = f'http://localhost:8000/api/v1/monthly/prediction/{store_id}/generate'
    response = requests.post(generate_url)
    result = response.json()
    
    if result['status'] == 'exists':
        print('报告已存在')
        return get_prediction_report(store_id)
    
    print(f"开始生成报告，预计时间: {result['estimated_time']}")
    
    # 轮询状态
    status_url = f'http://localhost:8000/api/v1/monthly/prediction/{store_id}/status'
    
    while True:
        time.sleep(poll_interval)
        
        response = requests.get(status_url)
        status = response.json()
        
        print(f"当前状态: {status['status']}")
        
        if status['status'] == 'exists':
            print('报告生成完成')
            return get_prediction_report(store_id)
        elif status['status'] == 'generating':
            elapsed = status.get('elapsed_seconds', 0)
            print(f"已等待 {elapsed} 秒...")
        else:
            raise Exception('报告生成失败')

# 使用示例
report = generate_and_wait_for_report('330155')
```

#### 4. 新店铺预测
```python
def predict_new_store(latitude, longitude, characteristics, poi_counts=None):
    url = 'http://localhost:8000/api/v1/newstore/predict'
    
    payload = {
        'latitude': latitude,
        'longitude': longitude,
        'characteristics': characteristics,
        'poiCounts': poi_counts or {
            'office': 0,
            'industrialLogistics': 0,
            'educationCulture': 0,
            'tourism': 0,
            'retailDining': 0
        }
    }
    
    response = requests.post(url, json=payload)
    response.raise_for_status()
    return response.json()

# 使用示例
result = predict_new_store(
    latitude=35.6762,
    longitude=139.6503,
    characteristics={
        'population': 50000,
        'storeLocation': '商业',
        'storeType': '1',
        'complexFacilities': '有',
        'parkingAvailable': '有',
        'storefrontArea': 120.5,
        'rent': 500000
    },
    poi_counts={
        'office': 150,
        'industrialLogistics': 20,
        'educationCulture': 30,
        'tourism': 10,
        'retailDining': 200
    }
)

print(f"新店铺ID: {result['new_store_id']}")
print(f"推荐预测销量: {result['top2_avg']:.2f} 日元")
print(f"相似店铺数量: {len(result['similar_stores'])}")
```

#### 5. 批量预测
```python
def batch_predict(store_ids):
    url = 'http://localhost:8000/api/v1/monthly/prediction/batch'
    response = requests.post(url, json={'storeIds': store_ids})
    response.raise_for_status()
    return response.json()

# 使用示例
store_ids = ['330155', '271122', '281092']
reports = batch_predict(store_ids)

for report in reports:
    print(f"{report['shop_name']}: QWK={report['train_metrics']['qwk']:.4f}")
```

---

## 性能优化建议

### 1. 任务1：月度销量预测

**首次预测优化**
- 如果店铺已有历史反思记录，使用 `skip_train=true` 可节省 50% 时间
- 建议先调用 `/generate` 接口异步生成，避免阻塞前端

**批量预测优化**
- 避免同时请求大量店铺（建议每批不超过5个）
- 使用 `/generate` + 轮询状态的方式，而不是直接调用 `/prediction`

**缓存策略**
- 预测报告会保存在 `results/predictions/` 目录
- 已生成的报告可直接读取，无需重新生成
- 建议前端缓存报告数据，减少重复请求

### 2. 任务2：新店铺预测

**请求优化**
- 单次预测需要 30-60 秒，建议显示加载状态
- 可以先调用 `/health` 检查服务是否就绪

**数据准备**
- 确保 FAISS 索引已预先构建
- 卫星图像会自动下载并缓存

**并发限制**
- 建议限制并发预测请求数（最多2-3个）
- 避免同时下载大量卫星图像

---

## 常见问题 (FAQ)

### Q1: 预测报告生成需要多长时间？
**A**: 
- 有历史反思记录：5-10分钟
- 无历史记录（首次）：10-15分钟
- 建议使用异步生成 + 轮询状态的方式

### Q2: 如何判断预测质量？
**A**: 主要看以下指标：
- **QWK（二次加权Kappa）**: > 0.8 为优秀，> 0.6 为良好
- **Accuracy（准确率）**: > 0.7 为可接受
- **MAE（平均绝对误差）**: < 0.5 为理想

### Q3: 新店铺预测的相似度如何计算？
**A**: 使用 527 维向量的余弦相似度：
- 512维：SatCLIP 卫星图像特征
- 10维：POI 特征（5类 × 2个统计值）
- 5维：店铺属性特征

### Q4: 为什么新店铺预测返回多个预测值？
**A**: 
- `top1_prediction`: 最相似店铺的预测（可能过拟合）
- `top2_avg`: Top2 平均值（推荐使用，平衡准确性和稳定性）
- `top3_avg` ~ `top5_avg`: 更保守的预测

### Q5: API 支持 HTTPS 吗？
**A**: 当前版本仅支持 HTTP。生产环境建议：
- 使用 Nginx 反向代理配置 HTTPS
- 或使用云服务商的负载均衡器

### Q6: 如何处理超时问题？
**A**: 
- 任务1：使用 `/generate` 异步接口，避免同步等待
- 任务2：增加客户端超时时间至 120 秒
- 服务端已配置扩展超时（见 `start_api_extended_timeout.sh`）

### Q7: 支持跨域请求吗？
**A**: 是的，API 已配置 CORS，允许所有来源（`*`）。生产环境建议限制为特定域名。

---

## 更新日志

### v2.0.0 (2026-03-12)
- ✅ 完整的任务1月度销量预测 API
- ✅ 完整的任务2新店铺预测 API
- ✅ 异步预测生成支持
- ✅ 预测状态轮询
- ✅ 批量预测支持
- ✅ 完整的错误处理
- ✅ Swagger/ReDoc 文档

---

## 技术支持

### 在线文档
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 项目文件
- API 主文件: `api/main.py`
- 路由定义: `api/routers/`
- 数据模型: `api/models.py`
- 业务逻辑: `api/services.py`
- 配置文件: `api/config.py`

### 相关文档
- 任务1详细说明: `task1_monthly_prediction/README.md`
- 任务2详细说明: `task2_newstore_prediction/README.md`
- 前端集成指南: `api/FRONTEND_INTEGRATION.md`
- 部署指南: `api/DEPLOYMENT.md`

---

**文档版本**: 1.0.0  
**最后更新**: 2026-03-12  
**维护者**: 开发团队
