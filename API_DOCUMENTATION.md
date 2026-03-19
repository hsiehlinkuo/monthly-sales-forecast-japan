# 店铺销量预测系统 API 说明（代码实扫版）

最后更新：2026-03-18（按当前后端代码实际行为扫描）

## 1. 文档范围与基线

本说明基于以下代码路径逐项核对：

- `api/main.py`
- `api/routers/task1_monthly.py`
- `api/routers/task2_newstore.py`
- `api/schemas/task1.py`
- `api/schemas/task2.py`
- `api/service_layer/task1_api_service.py`
- `api/service_layer/task2_service.py`
- `api/service_layer/task2_components/predict_flow.py`
- `api/error_handlers.py`

本文只描述“前端会调用到”的 HTTP 接口契约，不描述内部 Python 函数调用细节。

## 2. 全局约定

### 2.1 Base URL 与路径别名

- 主路径前缀：`/api/v1/*`
- 兼容别名（默认开启）：`/api/api/v1/*`
- 说明：当 `ENABLE_DOUBLE_API_PREFIX_ALIAS=true`（默认）时，两套路径完全等价；本文统一使用主路径展示。

### 2.2 请求/响应格式

- 内容类型：`application/json`
- 字符编码：`UTF-8`
- 成功响应：按各接口 `response_model` 或实际文件内容返回。

### 2.3 请求头与追踪

- `X-Request-ID`：可选。前端传入则原样透传回响应头；未传则后端自动生成。
- `Authorization`、`clientid`：当前代码会读取日志上下文，但不做鉴权拦截（即当前默认放行）。

### 2.4 错误响应格式（重点）

#### A. `HTTPException` 与未捕获异常（统一包装）

格式如下：

```json
{
  "success": false,
  "error": {
    "code": "HTTP_404",
    "message": "店铺 UNKNOWN 不存在",
    "detail": "店铺 UNKNOWN 不存在",
    "status_code": 404
  },
  "meta": {
    "timestamp": "2026-03-18T20:26:15.865110",
    "path": "/api/v1/monthly/stores/UNKNOWN",
    "method": "GET",
    "request_id": "21c1da8bb8ed4958b279db4d33293a4b"
  }
}
```

#### B. 请求参数校验错误（`422`，FastAPI 默认格式）

`422` 仍为 FastAPI 默认 `{"detail": [...]}`，不是上面的统一包装。

### 2.5 接口总览

| 模块 | 方法 | 路径 |
|---|---|---|
| Root | GET | `/` |
| Root | GET | `/health` |
| Task1 | GET | `/api/v1/monthly/stores` |
| Task1 | GET | `/api/v1/monthly/stores/search` |
| Task1 | GET | `/api/v1/monthly/stores/{store_id}` |
| Task1 | GET | `/api/v1/monthly/prediction/{store_id}` |
| Task1 | POST | `/api/v1/monthly/prediction/batch` |
| Task1 | POST | `/api/v1/monthly/prediction/{store_id}/generate` |
| Task1 | GET | `/api/v1/monthly/prediction/{store_id}/status` |
| Task1 | GET | `/api/v1/monthly/prediction/{store_id}/process` |
| Task1 | POST | `/api/v1/monthly/prediction/{store_id}/predict-now` |
| Task1 | GET | `/api/v1/monthly/runs` |
| Task1 | GET | `/api/v1/monthly/runs/overview` |
| Task1 | GET | `/api/v1/monthly/runs/dashboard` |
| Task1 | GET | `/api/v1/monthly/runs/{run_id}/manifest` |
| Task1 | GET | `/api/v1/monthly/runs/{run_id}/progress` |
| Task1 | GET | `/api/v1/monthly/runs/{run_id}/events` |
| Task1 | GET | `/api/v1/monthly/runs/{run_id}/checkpoints` |
| Task1 | GET | `/api/v1/monthly/runs/{run_id}/checkpoints/{stage}` |
| Task2 | POST | `/api/v1/newstore/predict` |
| Task2 | GET | `/api/v1/newstore/candidate-stores/{store_location}` |
| Task2 | GET | `/api/v1/newstore/predictions/{store_id}` |
| Task2 | GET | `/api/v1/newstore/predictions` |
| Task2 | GET | `/api/v1/newstore/health` |
| Task2 | POST | `/api/v1/newstore/warmup` |
| Task2 | GET | `/api/v1/newstore/runtime` |

---

## 3. Root 接口

### 3.1 获取服务信息

- 方法：`GET`
- 路径：`/`
- 说明：返回服务名、版本和任务入口信息。

#### 成功响应示例

```json
{
  "service": "店铺销量预测系统",
  "version": "2.0.0",
  "tasks": {
    "task1": {
      "name": "月度销量预测",
      "endpoint": "/api/v1/monthly",
      "docs": "/docs#/任务1：月度销量预测"
    },
    "task2": {
      "name": "新店铺预测",
      "endpoint": "/api/v1/newstore",
      "docs": "/docs#/任务2：新店铺预测"
    }
  }
}
```

### 3.2 全局健康检查

- 方法：`GET`
- 路径：`/health`
- 说明：仅返回 API 进程级健康，不包含 Task2 模型加载状态。

#### 成功响应示例

```json
{
  "status": "healthy",
  "timestamp": "2026-03-18T20:30:00.000000"
}
```

---

## 4. Task1（月度销量预测）接口

### 4.1 获取店铺列表

- 方法：`GET`
- 路径：`/api/v1/monthly/stores`
- 说明：返回可用于任务1预测的店铺基础信息。

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| storeId | string | 店铺ID |
| storeName | string | 店铺名称 |
| latitude | number | 纬度 |
| longitude | number | 经度 |
| address | string \| null | 地址（可能为空） |
| prefecture | string \| null | 都道府县（可能为空） |
| city | string \| null | 城市（可能为空） |

### 4.2 搜索店铺

- 方法：`GET`
- 路径：`/api/v1/monthly/stores/search`
- Query 参数：
  - `q`（必填，`min_length=1`）：搜索关键词
- 说明：按店铺ID/名称/地址/城市做包含匹配。

### 4.3 获取单店铺信息

- 方法：`GET`
- 路径：`/api/v1/monthly/stores/{store_id}`
- Path 参数：
  - `store_id`：店铺ID
- 说明：店铺不存在时返回 `404`（统一错误包装）。

### 4.4 获取预测报告（可触发后台生成）

- 方法：`GET`
- 路径：`/api/v1/monthly/prediction/{store_id}`
- Path 参数：
  - `store_id`：店铺ID

#### 行为说明（关键）

1. 若报告文件已存在，返回“可直接展示”的报告结构。
2. 若报告不存在且当前未在生成中，接口会立即启动后台生成任务，并返回“占位报告”。
3. 若该店已在生成中，返回同结构的“生成中占位报告”，包含已耗时信息。

#### 成功响应结构（报告态）

| 字段 | 类型 | 说明 |
|---|---|---|
| storeId | string | 店铺ID |
| storeName | string | 店铺名称 |
| errorMetrics.mae | number | MAE |
| errorMetrics.mape | number | MAPE |
| errorMetrics.wmape | number | WMAPE |
| monthlyData[] | array | 月度结果 |
| monthlyData[].month | string | 预测月份 |
| monthlyData[].predictionSales | number | 预测销量 |
| monthlyData[].actualSales | number \| null | 实际销量 |
| monthlyData[].reasoning | string[] | 推理说明 |
| generatedAt | string | 响应生成时间（ISO） |

#### 成功响应结构（生成中占位态）

在报告态基础上，额外可能出现：

| 字段 | 类型 | 说明 |
|---|---|---|
| status | string | `generating` |
| message | string | 生命周期提示 |
| isPlaceholder | boolean | `true` |
| hasReflections | boolean \| null | 是否已有完整反思数据 |
| estimatedTime | string \| null | 估计耗时（`5-10分钟` 或 `10-15分钟`） |

#### 占位态示例

```json
{
  "storeId": "330155",
  "storeName": "蒲田店",
  "errorMetrics": { "mae": 0.0, "mape": 0.0, "wmape": 0.0 },
  "monthlyData": [],
  "generatedAt": "2026-03-18T20:30:00.000000",
  "status": "generating",
  "message": "预测报告不存在，已启动后台生成",
  "isPlaceholder": true,
  "hasReflections": true,
  "estimatedTime": "5-10分钟"
}
```

### 4.5 批量获取预测报告

- 方法：`POST`
- 路径：`/api/v1/monthly/prediction/batch`
- 请求体：

```json
{
  "storeIds": ["330155", "271122"]
}
```

#### 请求约束

| 字段 | 约束 |
|---|---|
| storeIds | 必填，最少1个元素 |

#### 行为说明

- 只返回“当前已存在报告”的店铺。
- 不会为缺失报告店铺触发后台生成。
- 如果请求ID都无报告，返回空数组 `[]`。

### 4.6 异步触发报告生成

- 方法：`POST`
- 路径：`/api/v1/monthly/prediction/{store_id}/generate`
- Path 参数：
  - `store_id`：店铺ID

#### 返回状态

| status | 含义 |
|---|---|
| exists | 报告已存在，无需生成 |
| generating | 已在生成中，或本次已成功创建后台任务 |

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| store_id | string | 店铺ID |
| status | string | 生命周期状态 |
| message | string | 文本说明 |
| elapsed_seconds | number \| null | 已耗时（仅已在生成中时） |
| has_reflections | boolean \| null | 是否已有完整反思数据 |
| estimated_time | string \| null | 预计耗时 |

### 4.7 查询报告生成状态

- 方法：`GET`
- 路径：`/api/v1/monthly/prediction/{store_id}/status`
- Path 参数：
  - `store_id`：店铺ID

#### 返回状态

| status | 含义 |
|---|---|
| exists | 报告文件已存在 |
| generating | 正在后台生成 |
| not_found | 当前既无报告也无在途任务 |

### 4.8 预测过程聚合（单接口）

- 方法：`GET`
- 路径：`/api/v1/monthly/prediction/{store_id}/process`
- Path 参数：
  - `store_id`：店铺ID
- Query 参数：
  - `auto_start`（可选，默认 `true`）：若报告不存在，是否自动触发后台生成
  - `events_limit`（可选，默认 `200`，范围 `1..2000`）
  - `events_offset`（可选，默认 `0`，`>=0`）

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| store_id | string | 店铺ID |
| lifecycle | object | 生命周期状态（同 `/status`） |
| report | object \| null | 预测报告（生成中可能是占位报告） |
| latest_run | object \| null | 最近一次运行摘要（run_id、status、mode、时间） |
| progress | object \| null | 最近运行阶段进度 |
| events | object \| null | 最近运行事件列表 |
| checkpoints | object \| null | 最近运行checkpoint列表 |
| poll_after_seconds | number | 建议前端轮询间隔（秒） |

#### 使用建议

- 前端只需轮询本接口即可驱动“生成中/完成/失败排查”全流程页面。
- 当 `lifecycle.status=generating` 时，按 `poll_after_seconds` 继续轮询。
- 当 `lifecycle.status=exists` 且 `report` 非空时，切换为最终报告展示。

### 4.9 实时预测（同步执行）

- 方法：`POST`
- 路径：`/api/v1/monthly/prediction/{store_id}/predict-now`
- Query 参数：
  - `skip_train`（可选，默认 `true`）

#### 行为说明

- 直接调用任务1工作流同步预测并返回 `evaluation`。
- 当 `skip_train=true`：倾向跳过训练阶段。
- 当 `skip_train=false`：会执行训练流程（耗时更长）。

#### 成功响应示例

```json
{
  "store_id": "330155",
  "status": "success",
  "message": "预测完成",
  "evaluation": {}
}
```

#### 常见错误

- `503`：任务1模块不可用（提示改走 `/generate` 异步接口）
- `500`：预测失败或异常

### 4.10 运行列表

- 方法：`GET`
- 路径：`/api/v1/monthly/runs`
- Query 参数：
  - `limit`（默认 `20`，范围 `1..200`）
  - `offset`（默认 `0`，`>=0`）
  - `shop_id`（可选）

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| total | number | 总记录数 |
| limit | number | 分页大小 |
| offset | number | 分页偏移 |
| runs[] | array | 运行摘要 |
| runs[].run_id | string | 运行ID |
| runs[].created_at | string \| null | 创建时间 |
| runs[].updated_at | string \| null | 更新时间 |
| runs[].shop_id | string \| null | 店铺ID |
| runs[].shop_name | string \| null | 店铺名 |
| runs[].mode | string \| null | 运行模式 |
| runs[].status | string | `completed/running/failed/unknown` |
| runs[].stage_count | number | 阶段总数 |
| runs[].completed_stage_count | number | 已完成阶段数 |

### 4.11 运行总览

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/overview`
- Query 参数：
  - `scan_limit`（默认 `100`，范围 `1..2000`）
  - `shop_id`（可选）

#### 说明

- 聚合输出状态分布、最近失败、关键阶段耗时统计和当前活跃生成任务。

#### 关键字段

| 字段 | 说明 |
|---|---|
| status_counts | 各状态计数 |
| latest_run | 最近一次运行摘要 |
| latest_failed_run | 最近失败运行摘要 |
| key_stage_metrics | 阶段耗时统计（samples/avg_sec/p95_sec/max_sec） |
| active_prediction_jobs | 当前后台生成中的店铺与已耗时 |

### 4.12 运行看板

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/dashboard`
- Query 参数：
  - `scan_limit`（默认 `200`，范围 `1..5000`）
  - `recent_limit`（默认 `20`，范围 `1..200`）
  - `shop_id`（可选）

#### 说明

- 返回 `overview + timeline + failure_summary`，适合前端单页治理面板。

### 4.13 运行 Manifest

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/{run_id}/manifest`
- 说明：返回指定 run 的 `manifest.json` 原始内容（结构允许扩展字段）。

### 4.14 运行 Progress

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/{run_id}/progress`
- 说明：返回指定 run 的 `progress.json` 原始内容（含阶段状态、耗时、错误等）。

### 4.15 运行 Events

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/{run_id}/events`
- Query 参数：
  - `limit`（默认 `200`，范围 `1..2000`）
  - `offset`（默认 `0`，`>=0`）

#### 说明

- 读取并分页 `events.jsonl`。
- 若事件文件不存在，返回空列表，不报错。

### 4.16 运行 Checkpoints 列表

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/{run_id}/checkpoints`
- 说明：返回阶段快照文件列表（`stage/file/size_bytes/updated_at`）。

### 4.17 运行 Checkpoint 明细

- 方法：`GET`
- 路径：`/api/v1/monthly/runs/{run_id}/checkpoints/{stage}`
- 说明：返回指定阶段快照 JSON 内容（结构因阶段不同而不同）。

---

## 5. Task2（新店铺预测）接口

### 5.1 新店铺预测

- 方法：`POST`
- 路径：`/api/v1/newstore/predict`

#### 请求体结构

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
    "storefrontArea": 150,
    "rent": 500000
  },
  "poiCounts": {
    "office": 25,
    "industrialLogistics": 8,
    "educationCulture": 12,
    "tourism": 5,
    "retailDining": 45
  }
}
```

#### 请求字段约束

| 字段 | 类型 | 约束 |
|---|---|---|
| latitude | number | 必填，`-90 <= latitude <= 90` |
| longitude | number | 必填，`-180 <= longitude <= 180` |
| characteristics.population | number | 必填，`> 0` |
| characteristics.storeLocation | string | 必填，去空白后不能为空 |
| characteristics.storeType | string | 必填，去空白后不能为空 |
| characteristics.complexFacilities | string | 必填，去空白后不能为空 |
| characteristics.parkingAvailable | string | 必填，去空白后不能为空 |
| characteristics.storefrontArea | number | 必填，`> 0` |
| characteristics.rent | number | 必填，`> 0` |
| poiCounts.office | number | 可选，默认0，`>=0` |
| poiCounts.industrialLogistics | number | 可选，默认0，`>=0` |
| poiCounts.educationCulture | number | 可选，默认0，`>=0` |
| poiCounts.tourism | number | 可选，默认0，`>=0` |
| poiCounts.retailDining | number | 可选，默认0，`>=0` |

#### 入参标准化映射（后端内部）

| 前端字段 | 后端标准字段 | 规则 |
|---|---|---|
| `storeLocation` | `store_location` | 例如 `商业 -> 商店街`，`车站前 -> 駅前` |
| `storeType` | `store_type` | `1 -> Building`，`2 -> Roadside` |
| `complexFacilities` | `complex_facilities` | `有/yes/1 -> Yes`，`无/no/0 -> No` |
| `parkingAvailable` | `parking` | 同上 |
| `poiCounts.*` | `poi_counts.*` | 字段名转 snake_case |

#### 成功响应结构

| 字段 | 类型 | 说明 |
|---|---|---|
| top1_prediction | number | Top1预测值 |
| top2_avg | number | Top2累积平均 |
| top3_avg | number | Top3累积平均（兼容字段） |
| top4_avg | number | Top4累积平均（兼容字段） |
| top5_avg | number | Top5累积平均（兼容字段） |
| similar_stores[] | array | 相似店铺列表 |
| similar_stores[].store_id | string | 店铺ID |
| similar_stores[].store_name | string | 店铺名称 |
| similar_stores[].latitude | number | 纬度 |
| similar_stores[].longitude | number | 经度 |
| similar_stores[].avg_sales | number \| null | 参考基线销量 |
| similar_stores[].predicted_sales | number \| null | 该参考店铺对应预测值 |
| similar_stores[].rank | number \| null | 参考店铺排名（后端直出） |
| similar_stores[].baseline | number \| null | Baseline列（后端直出） |
| similar_stores[].prediction | number \| null | Prediction列（后端直出） |
| similar_stores[].cumulative_avg | number \| null | Cumulative Avg列（后端直出） |
| similar_stores[].cumulative_error | number \| null | Cumulative Error %列（后端直出） |
| similar_stores[].cumulative_error_pct | number \| null | Cumulative Error %别名（后端直出） |
| similar_stores[].baseline_sales | number \| null | Baseline列别名（后端直出） |
| similar_stores[].prediction_sales | number \| null | Prediction列别名（后端直出） |
| similar_stores[].cumulative_average | number \| null | Cumulative Avg列别名（后端直出） |

#### 成功响应示例

```json
{
  "similar_stores": [
    {
      "store_id": "274316",
      "store_name": "鴻池本町店",
      "latitude": 34.68,
      "longitude": 135.54,
      "avg_sales": 7496324.694,
      "predicted_sales": 5620000.0
    }
  ],
  "top1_prediction": 5620000.0,
  "top2_avg": 6450000.0,
  "top3_avg": 5183333.333333333,
  "top4_avg": 5092500.0,
  "top5_avg": 4930000.0
}
```

#### 超时与降级策略（代码真实行为）

1. 总预测超时预算：`NEWSTORE_PREDICT_TIMEOUT_SEC`（默认 `540` 秒）。
2. 服务初始化预算：`NEWSTORE_INIT_TIMEOUT_SEC`（默认 `8` 秒，且不超过总预算）。
3. 初始化阶段超时或 `503`：优先走候选店铺快速预测（metadata/FAISS 降级路径）。
4. 预测阶段超时：返回候选店铺快速预测结果。
5. 若候选快速预测失败：返回 mock（此路径用于兜底，避免整请求硬失败）。
6. 若开启 `NEWSTORE_FORCE_MOCK_PREDICT=true`：直接 mock，不走真实流程。
7. 若开启 `NEWSTORE_ALLOW_MOCK_FALLBACK=true`：初始化 `503` 场景允许回退 mock。

### 5.2 查询候选店铺

- 方法：`GET`
- 路径：`/api/v1/newstore/candidate-stores/{store_location}`
- Path 参数：
  - `store_location`：输入店舗立地（可传中文/日文/英文映射值）
- Query 参数：
  - `limit`（默认 `200`，范围 `1..2000`）

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| store_location | string | 标准化后的店舗立地 |
| requested_store_location | string | 原始请求值 |
| count | number | 候选数量 |
| candidates | array | 候选店铺列表 |
| degraded_mode | boolean \| null | 是否走降级路径 |
| service_initialized | boolean \| null | 服务是否已初始化 |
| mode | string \| null | 例如 `lightweight_probe` |
| note | string \| null | 附加说明 |

#### 行为说明

- 该接口默认启用“轻量探针”。
- 当 Task2 服务未初始化时，优先直接走 metadata/FAISS 降级候选查询，避免首次请求触发重模型初始化。

### 5.3 查询单个预测明细

- 方法：`GET`
- 路径：`/api/v1/newstore/predictions/{store_id}`
- Path 参数：
  - `store_id`：新店铺ID（如 `NS_20260318194218`）

#### 行为说明

- 直接读取 `results/task2_predictions/{store_id}.json` 并原样返回。
- 文件不存在返回 `404`。

#### 常见返回结构（示例键）

```json
{
  "prediction_info": {},
  "input_data": {},
  "prediction_results": {},
  "similar_stores": [],
  "reasoning": ""
}
```

### 5.4 查询预测列表

- 方法：`GET`
- 路径：`/api/v1/newstore/predictions`
- Query 参数：
  - `limit`（默认 `10`，范围 `1..100`）
  - `offset`（默认 `0`，`>=0`）

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| total | number | 总数 |
| limit | number | 分页大小 |
| offset | number | 分页偏移 |
| predictions[] | array | 列表项 |
| predictions[].store_id | string | 新店铺ID |
| predictions[].prediction_time | string | 预测时间 |
| predictions[].top1_prediction | number | Top1预测值 |
| predictions[].location.latitude | number | 纬度 |
| predictions[].location.longitude | number | 经度 |
| predictions[].store_location | string \| null | 店舗立地 |

#### 兼容说明

- 历史文件里若位置是 `lat/lon`，后端会归一化为 `latitude/longitude` 输出。

### 5.5 Task2 健康检查

- 方法：`GET`
- 路径：`/api/v1/newstore/health`

#### 响应字段（统一包含运行态）

| 字段 | 类型 | 说明 |
|---|---|---|
| status | string | `healthy` / `unhealthy` |
| faiss_loaded | boolean \| null | FAISS 是否已加载 |
| faiss_index_size | number \| null | 索引大小 |
| mode | string \| null | 例如 `lightweight_probe` |
| missing_files | string[] \| null | 缺失文件列表 |
| error | string \| null | 错误信息 |
| service_initialized | boolean | 服务是否已初始化 |
| service_initializing | boolean \| null | 是否在初始化中 |
| warmup | object | 预热状态 |
| latest_prediction_metrics | object \| null | 最近一次预测指标 |

#### 行为说明

- 该接口默认启用轻量探针模式：服务未初始化时不强制拉起重模型。
- 若环境变量缺失或索引文件缺失，返回 `503`。

### 5.6 触发预热

- 方法：`POST`
- 路径：`/api/v1/newstore/warmup`
- Query 参数：
  - `force`（默认 `false`）

#### 行为说明

- `force=false`：若已成功预热，通常不会重复触发。
- `force=true`：强制重新触发后台预热。

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| started | boolean | 本次请求是否真正触发了预热 |
| service_initialized | boolean | 当前服务初始化状态 |
| service_initializing | boolean \| null | 是否正在初始化 |
| warmup | object | 预热状态详情 |
| latest_prediction_metrics | object \| null | 最近预测指标 |

### 5.7 运行时状态

- 方法：`GET`
- 路径：`/api/v1/newstore/runtime`

#### 响应字段

| 字段 | 类型 | 说明 |
|---|---|---|
| service_initialized | boolean | 服务是否已初始化 |
| service_initializing | boolean \| null | 是否正在初始化 |
| warmup.state | string | `idle/running/succeeded/failed` |
| warmup.error | string \| null | 预热错误信息 |
| warmup.attempts | number | 预热尝试次数 |
| warmup.started_at | string \| null | 预热开始时间 |
| warmup.finished_at | string \| null | 预热结束时间 |
| warmup.service_initialized | boolean | 预热时服务状态 |
| latest_prediction_metrics | object \| null | 最近预测耗时与分阶段指标 |

---

## 6. 前端联调重点注意事项

### 6.1 Task1 的“报告态”和“生成态”是同一接口返回

`GET /api/v1/monthly/prediction/{store_id}` 始终返回报告结构，但生成中时会带：

- `status="generating"`
- `isPlaceholder=true`
- `monthlyData=[]`

前端应先判断 `isPlaceholder` / `status`，再决定是否展示报告详情。

### 6.2 Task2 报告页字段兼容

`POST /api/v1/newstore/predict` 当前明确返回以下兼容字段：

- `top1_prediction`、`top2_avg`、`top3_avg`、`top4_avg`、`top5_avg`
- `similar_stores[].avg_sales`
- `similar_stores[].predicted_sales`
- `similar_stores[].latitude`
- `similar_stores[].longitude`
- `similar_stores[].rank`
- `similar_stores[].baseline` / `similar_stores[].baseline_sales`
- `similar_stores[].prediction` / `similar_stores[].prediction_sales`
- `similar_stores[].cumulative_avg` / `similar_stores[].cumulative_average`
- `similar_stores[].cumulative_error` / `similar_stores[].cumulative_error_pct`

### 6.3 422 错误体格式不同

参数校验失败（422）是 FastAPI 默认 `detail[]` 数组，不是统一 `success:false` 包装。

---

## 7. 环境变量（与接口行为强相关）

### 7.1 Task2 必填

| 变量 | 说明 |
|---|---|
| MAPBOX_TOKEN | 卫星图下载 |
| OPENAI_API_KEY | LLM 调用 |
| OPENAI_BASE_URL | LLM 服务地址 |
| OPENAI_MODEL | 模型名 |

### 7.2 Task2 常用可选

| 变量 | 默认值 | 说明 |
|---|---|---|
| FAISS_INDEX_PATH | `vector_db/faiss_index.faiss` | 索引路径 |
| METADATA_PATH | `vector_db/store_metadata.csv` | 元数据路径 |
| NEWSTORE_PREDICT_TIMEOUT_SEC | `540` | 总超时预算 |
| NEWSTORE_INIT_TIMEOUT_SEC | `8` | 初始化超时预算 |
| NEWSTORE_ALLOW_MOCK_FALLBACK | `false` | 允许 503 回退 mock |
| NEWSTORE_FORCE_MOCK_PREDICT | `false` | 强制 mock 预测 |
| TASK2_WARMUP_ON_STARTUP | `false` | 启动时自动预热 |

### 7.3 全局可选

| 变量 | 默认值 | 说明 |
|---|---|---|
| ENABLE_DOUBLE_API_PREFIX_ALIAS | `true` | 开启 `/api/api/v1/*` 别名 |
| CORS_ALLOW_ORIGINS | 本地常用端口列表 | CORS 白名单 |
| DEBUG_REQUEST_LOG | `false` | 是否打印请求调试日志 |

---

## 8. 启动与检查

```bash
pip install -r requirements.txt
python -m api.main
```

启动后建议先验证：

- `GET /health`
- `GET /api/v1/newstore/health`
- `GET /api/v1/monthly/stores`
