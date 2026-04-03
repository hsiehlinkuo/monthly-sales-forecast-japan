# Task1 `/process` 接口详细说明

本文档说明任务1历史店铺预测使用的聚合接口：

- `GET /api/v1/monthly/prediction/{store_id}/process`

该接口适合前端直接接入，因为它同时返回：

- 预测报告状态
- 预测结果
- 最近一次运行信息
- 运行进度
- 运行事件
- 建议轮询间隔

---

## 1. 接口概述

### 1.1 接口地址

```http
GET /api/v1/monthly/prediction/{store_id}/process
```

### 1.2 典型用途

该接口用于任务1历史店铺预测页面，特别适合以下场景：

- 用户在地图上选中一个店铺后点击“预测”
- 页面需要自动启动预测任务
- 页面需要轮询预测进度
- 页面需要在预测完成后展示结果
- 页面需要展示后台运行阶段和事件日志

### 1.3 设计目标

该接口是一个“单接口聚合查询”接口，目的是避免前端分别调用多个接口。

它把下面几类能力合并到了一次响应中：

- 报告是否存在
- 报告是否正在生成
- 预测结果是什么
- 最近一次运行进度到哪一步
- 最近一次运行产生了哪些事件
- 前端应该多久后再轮询一次

---

## 2. 请求参数

### 2.1 Path 参数

#### `store_id`

店铺 ID。

示例：

```text
330155
```

---

### 2.2 Query 参数

#### `auto_start`

是否在报告不存在时自动启动后台预测任务。

- 类型：`boolean`
- 默认值：`true`

说明：

- `true`：如果该店铺当前还没有预测结果，会自动启动后台生成
- `false`：只查询当前状态，不自动启动

---

#### `input_code`

前端选择的预测方案编码。

- 类型：`string`
- 可选值：`11`、`12`、`22`、`32`、`42`、`52`

说明：

- 该参数用于控制本次预测实际允许使用的数据组合和 prompt 模板
- 同一家店铺不同 `input_code` 的结果会分开缓存
- 前端在一次完整预测流程中必须始终传同一个 `input_code`

映射关系如下：

| 前端显示文案 | `input_code` |
|---|---|
| 销售 + 趋势 | `11` |
| 销售 + 趋势（详细分析） | `12` |
| 销售 + 趋势 + 地图 | `22` |
| 全部数据（最准确） | `32` |
| 销售 + 趋势 + 地图 + 人流 | `42` |
| 销售 + 趋势 + 地图 + 促销 | `52` |

---

#### `events_limit`

返回事件数量上限。

- 类型：`integer`
- 默认值：`200`
- 最小值：`1`
- 最大值：`2000`

---

#### `events_offset`

事件分页偏移量。

- 类型：`integer`
- 默认值：`0`
- 最小值：`0`

---

## 3. 请求示例

### 3.1 常规推荐用法

用户选择“全部数据（最准确）”：

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=true&input_code=32
```

用户选择“销售 + 趋势 + 地图 + 人流”：

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=true&input_code=42
```

---

### 3.2 只查询，不自动启动

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=false&input_code=32
```

---

### 3.3 带事件分页参数

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=true&input_code=32&events_limit=100&events_offset=0
```

---

## 4. 响应结构

响应模型定义见：

- [api/schemas/task1.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/api/schemas/task1.py#L360)

接口返回结构如下：

```json
{
  "store_id": "330155",
  "lifecycle": {
    "store_id": "330155",
    "status": "generating",
    "message": "预测报告正在生成中",
    "elapsed_seconds": 12,
    "has_reflections": true,
    "estimated_time": "5-10分钟"
  },
  "report": {
    "storeId": "330155",
    "storeName": "山陽下市店",
    "errorMetrics": {
      "mae": 0.0,
      "mape": 0.0,
      "wmape": 0.0
    },
    "monthlyData": [],
    "generatedAt": "2026-03-31T15:00:00",
    "status": "generating",
    "message": "预测报告不存在，已启动后台生成",
    "isPlaceholder": true,
    "hasReflections": true,
    "estimatedTime": "5-10分钟"
  },
  "latest_run": {
    "run_id": "task1_20260331_xxx",
    "status": "running",
    "created_at": "2026-03-31T15:00:00",
    "updated_at": "2026-03-31T15:00:12",
    "mode": "parallel"
  },
  "progress": {
    "run_id": "task1_20260331_xxx",
    "updated_at": "2026-03-31T15:00:12",
    "stages": {
      "data_check": {
        "status": "completed",
        "duration_sec": 0.31,
        "metrics": {},
        "error": null,
        "updated_at": "2026-03-31T15:00:01"
      },
      "data_prepare": {
        "status": "running",
        "duration_sec": null,
        "metrics": {},
        "error": null,
        "updated_at": "2026-03-31T15:00:12"
      }
    }
  },
  "events": {
    "run_id": "task1_20260331_xxx",
    "total": 12,
    "limit": 200,
    "offset": 0,
    "events": []
  },
  "checkpoints": {
    "run_id": "task1_20260331_xxx",
    "count": 2,
    "checkpoints": []
  },
  "poll_after_seconds": 3
}
```

---

## 5. 字段说明

### 5.1 顶层字段

#### `store_id`

当前查询的店铺 ID。

---

#### `lifecycle`

报告生命周期状态。

作用：

- 告诉前端当前报告是否存在
- 告诉前端当前是不是还在生成
- 告诉前端已经运行了多久

关键字段：

- `status`
  - `not_found`：报告不存在
  - `generating`：报告生成中
  - `exists`：报告已存在
- `message`：状态说明
- `elapsed_seconds`：已耗时秒数
- `has_reflections`：是否已有训练反思数据
- `estimated_time`：预计耗时

---

#### `report`

预测报告本体。

说明：

- 如果结果已准备好，`report` 就是最终展示数据
- 如果还在生成中，`report` 可能是一个占位对象

前端核心展示字段：

- `report.storeName`
- `report.errorMetrics`
- `report.monthlyData`

---

#### `latest_run`

最近一次运行摘要。

字段：

- `run_id`
- `status`
- `created_at`
- `updated_at`
- `mode`

常见用途：

- 页面上显示“最近一次运行状态”
- 诊断当前到底有没有真正后台任务在跑

---

#### `progress`

最近一次运行的阶段进度。

关键字段：

- `run_id`
- `updated_at`
- `stages`

其中 `stages` 是一个按阶段名组织的对象，例如：

- `data_check`
- `data_prepare`
- `train_preload`
- `train_predict`
- `train_reflect`
- `predict_preload`
- `predict_initial`
- `predict_reflection`
- `evaluate`

每个阶段里常见字段：

- `status`
  - `running`
  - `completed`
  - `failed`
- `duration_sec`
- `metrics`
- `error`
- `updated_at`

前端可用于展示进度条、步骤条、日志面板。

---

#### `events`

最近一次运行的结构化事件列表。

常见用途：

- 调试页面
- 展示后台任务执行过程
- 出错排查

---

#### `checkpoints`

最近一次运行保存的 checkpoint 列表。

通常用于：

- 开发排查
- 运维诊断

普通业务页面一般不一定需要展示。

---

#### `poll_after_seconds`

后端建议前端下次轮询间隔。

当前规则：

- 生成中：`3`
- 非生成中：`30`

建议前端优先使用这个字段作为轮询间隔。

---

## 6. 接口的实际功能

这个接口不是单纯“查报告”，它实际上整合了下面几项功能。

### 6.1 自动启动预测

当 `auto_start=true` 且当前报告不存在时：

- 会自动触发后台生成预测任务
- 同时立即返回一个“生成中”的占位响应

前端不需要先调 `/generate` 再调 `/status`

---

### 6.2 查询当前状态

接口内部会返回 `lifecycle`，告诉前端：

- 结果是否存在
- 当前是否生成中
- 已运行多久

---

### 6.3 返回最终报告

如果结果已经存在，`report` 会直接返回可展示的预测结果。

前端不需要额外再调用：

- `GET /prediction/{store_id}`

---

### 6.4 返回运行进度

如果最近有运行记录，接口还会返回：

- `latest_run`
- `progress`
- `events`
- `checkpoints`

前端可以直接拿这些字段做“过程页”或“调试面板”。

---

### 6.5 支持按 `input_code` 区分结果

同一家店铺如果选择不同方案：

- `11`
- `12`
- `22`
- `32`
- `42`
- `52`

后端会分别处理并分别缓存，不会串数据。

---

## 7. 功能实现逻辑

接口实现入口位于：

- [api/service_layer/task1_api_service.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/api/service_layer/task1_api_service.py#L434)

整体流程如下。

### 7.1 参数校验

接口先校验：

- `input_code` 是否合法
- `events_limit` 是否大于等于 1
- `events_offset` 是否大于等于 0

如果 `input_code` 非法，会返回 `400`。

---

### 7.2 获取报告

当 `auto_start=true` 时：

- 优先尝试读取现有报告
- 如果没有报告，则自动启动后台生成
- 返回“生成中”的占位数据

当 `auto_start=false` 时：

- 只查询报告
- 不自动触发生成

---

### 7.3 获取生命周期状态

接口会查询当前报告状态：

- 是否存在
- 是否生成中
- 是否不存在

然后把结果放到 `lifecycle` 字段。

---

### 7.4 查询最近一次运行

接口会按店铺 ID 查询最近一次 run：

- 读取 runs 列表
- 找到最新 run
- 提取 `run_id`

---

### 7.5 查询运行细节

若存在 `run_id`，接口继续查询：

- `progress`
- `events`
- `checkpoints`

最终一起聚合返回。

---

### 7.6 生成轮询建议

如果 `lifecycle.status === "generating"`：

- `poll_after_seconds = 3`

否则：

- `poll_after_seconds = 30`

---

## 8. `input_code` 的数据控制逻辑

`input_code` 不只是一个展示参数，它会直接影响后端实际使用的数据。

逻辑实现见：

- [task1_monthly_prediction/utils/input_selection.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/task1_monthly_prediction/utils/input_selection.py)
- [task1_monthly_prediction/nodes/data_prepare.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/task1_monthly_prediction/nodes/data_prepare.py)
- [task1_monthly_prediction/nodes/load_month.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/task1_monthly_prediction/nodes/load_month.py)

行为如下：

- `11`：只允许使用销售 + 趋势
- `12`：只允许使用销售 + 趋势，但使用详细分析 prompt
- `22`：只允许使用销售 + 趋势 + 地图
- `32`：允许使用全部数据
- `42`：允许使用销售 + 趋势 + 地图 + 人流
- `52`：允许使用销售 + 趋势 + 地图 + 促销

注意：

- 即使店铺有全部数据，如果传 `11`，后端也只会使用销售 + 趋势
- 如果传 `42` 但该店本身没有人流数据，后端不会伪造数据，只会在该方案允许范围内尽量使用实际存在的数据

---

## 9. 前端接入建议

### 9.0 推荐接入流程（方案A）

推荐前端按“先查店铺能力，再发起预测”的方式接入。

完整流程如下：

1. 用户在地图上选中店铺
2. 前端请求店铺接口获取该店铺的数据能力
3. 前端根据返回的 `availableInputCodes` 动态渲染预测方案下拉框
4. 用户选择具体方案
5. 前端调用 `/process?auto_start=true&input_code=xx`
6. 前端按 `poll_after_seconds` 轮询 `/process`
7. 预测完成后展示 `report`

推荐使用的店铺接口：

```http
GET /api/v1/monthly/stores/{store_id}
```

当前该接口会返回以下字段：

- `hasSatellite`
- `hasTraffic`
- `hasPromotion`
- `availableInputCodes`

示例：

```json
{
  "storeId": "330155",
  "storeName": "山陽下市店",
  "latitude": 35.556538,
  "longitude": 139.651388,
  "address": null,
  "prefecture": null,
  "city": null,
  "hasSatellite": true,
  "hasTraffic": true,
  "hasPromotion": false,
  "availableInputCodes": ["11", "12", "22", "42"]
}
```

含义：

- 该店铺有地图数据
- 该店铺有人流数据
- 该店铺没有促销数据
- 所以前端应该只显示：
  - `11`
  - `12`
  - `22`
  - `42`

不应显示：

- `32`
- `52`

这样可以避免前端在所有店铺上都显示“促销”或“全部数据”选项。

---

### 9.1 下拉框值映射

前端只保留一个下拉框即可。

建议数据结构：

```ts
const predictionOptions = [
  { label: '销售 + 趋势', value: '11' },
  { label: '销售 + 趋势（详细分析）', value: '12' },
  { label: '销售 + 趋势 + 地图', value: '22' },
  { label: '全部数据（最准确）', value: '32' },
  { label: '销售 + 趋势 + 地图 + 人流', value: '42' },
  { label: '销售 + 趋势 + 地图 + 促销', value: '52' },
]
```

前端真正渲染时，应当根据店铺接口返回的 `availableInputCodes` 进行过滤。

示例：

```ts
const allPredictionOptions = [
  { label: '销售 + 趋势', value: '11' },
  { label: '销售 + 趋势（详细分析）', value: '12' },
  { label: '销售 + 趋势 + 地图', value: '22' },
  { label: '全部数据（最准确）', value: '32' },
  { label: '销售 + 趋势 + 地图 + 人流', value: '42' },
  { label: '销售 + 趋势 + 地图 + 促销', value: '52' },
]

const storeResp = await fetch(`/api/v1/monthly/stores/${storeId}`)
const store = await storeResp.json()

const allowedCodes: string[] = store.availableInputCodes ?? ['11', '12']

const predictionOptions = allPredictionOptions.filter((item) =>
  allowedCodes.includes(item.value)
)
```

---

### 9.2 发起预测请求示例

```ts
const storeId = '330155'
const inputCode = '32'

const res = await fetch(
  `/api/v1/monthly/prediction/${storeId}/process?auto_start=true&input_code=${inputCode}`
)
const data = await res.json()
```

---

### 9.3 结果展示示例

```ts
if (data.report && data.report.status !== 'generating') {
  const report = data.report

  const storeName = report.storeName
  const errorMetrics = report.errorMetrics
  const monthlyData = report.monthlyData

  console.log(storeName)
  console.log(errorMetrics)
  console.log(monthlyData)
}
```

`monthlyData` 是前端绘图和表格最核心的数据：

```json
[
  {
    "month": "202404",
    "predictionSales": 1234567,
    "actualSales": 1180000,
    "reasoning": ["..."]
  }
]
```

建议展示方式：

- 折线图：`month` 对 `predictionSales`
- 对比图：`predictionSales` 与 `actualSales`
- 推理面板：`reasoning`

---

### 9.4 轮询示例

```ts
async function pollProcess(storeId: string, inputCode: string) {
  let shouldContinue = true

  while (shouldContinue) {
    const res = await fetch(
      `/api/v1/monthly/prediction/${storeId}/process?auto_start=true&input_code=${inputCode}`
    )
    const data = await res.json()

    renderPage(data)

    const lifecycleStatus = data.lifecycle?.status
    const reportStatus = data.report?.status
    const latestRunStatus = data.latest_run?.status

    const finished =
      lifecycleStatus === 'exists' ||
      (reportStatus && reportStatus !== 'generating') ||
      latestRunStatus === 'completed' ||
      latestRunStatus === 'failed'

    if (finished) {
      shouldContinue = false
      break
    }

    const seconds = data.poll_after_seconds ?? 3
    await new Promise((resolve) => setTimeout(resolve, seconds * 1000))
  }
}
```

---

### 9.5 关键注意事项

前端在同一次完整流程里，必须始终使用同一个 `input_code`。

例如用户本次选的是 `42`，那么以下接口都必须带 `42`：

- `/process?input_code=42`
- `/status?input_code=42`
- `/generate?input_code=42`
- `/predict-now?input_code=42`
- `/prediction/{store_id}?input_code=42`

否则可能读到另一个方案的缓存结果。

---

## 10. 常见状态处理建议

### 10.1 `generating`

说明：

- 后台正在生成中

前端建议：

- 显示加载中
- 展示 `progress` 和 `events`
- 按 `poll_after_seconds` 轮询

---

### 10.2 `exists`

说明：

- 报告已存在

前端建议：

- 直接展示 `report`
- 停止轮询

---

### 10.3 `not_found`

说明：

- 当前没有结果
- 若 `auto_start=false`，不会自动启动

前端建议：

- 提示用户点击预测
- 或者重新发起 `auto_start=true` 请求

---

## 11. 错误处理

### 11.1 非法 `input_code`

请求：

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=true&input_code=99
```

响应：

```json
{
  "detail": "不支持的 input_code: 99"
}
```

状态码：

```http
400 Bad Request
```

---

### 11.2 非法分页参数

如果：

- `events_limit < 1`
- `events_offset < 0`

也会返回 `400`。

---

## 12. 相关接口

虽然 `/process` 已经足够前端主流程使用，但仍有这些配套接口：

### 12.1 状态接口

```http
GET /api/v1/monthly/prediction/{store_id}/status?input_code=32
```

只看状态，不带完整过程聚合数据。

---

### 12.2 触发生成接口

```http
POST /api/v1/monthly/prediction/{store_id}/generate?input_code=32
```

只触发生成，不直接返回完整过程信息。

---

### 12.3 即时预测接口

```http
POST /api/v1/monthly/prediction/{store_id}/predict-now?skip_train=true&input_code=32
```

用于直接发起后台预测。

---

### 12.4 报告接口

```http
GET /api/v1/monthly/prediction/{store_id}?input_code=32
```

只拿报告，不拿过程聚合数据。

---

## 13. 推荐结论

对于前端历史店铺预测页面，推荐只把 `/process` 作为主接口。

推荐调用方式：

```http
GET /api/v1/monthly/prediction/{store_id}/process?auto_start=true&input_code={11|12|22|32|42|52}
```

原因：

- 一个接口就能完成“启动 + 查状态 + 查结果 + 查进度”
- 最适合页面轮询
- 能直接支持新的 6 种预测方案
