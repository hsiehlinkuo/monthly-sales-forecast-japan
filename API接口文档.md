# 店铺定位与销量预测系统 - API接口文档

## 目录
1. [店铺管理接口](#店铺管理接口)
2. [预测报告接口](#预测报告接口)
3. [新店铺预测接口](#新店铺预测接口)


---

## 店铺管理接口

### 1.1 获取所有店铺列表

**接口描述**：获取系统中所有店铺的基本信息

**请求方式**：`GET /api/stores`

**请求参数**：无

**返回响应**

HTTP 状态码：200

响应信息主体

| 参数名 | 类型 | 描述 |
|--------|------|------|
| storeId | string | 店铺ID |
| storeName | string | 店铺名称 |
| latitude | number | 纬度 |
| longitude | number | 经度 |
| address | string | 地址（可选） |
| prefecture | string | 都道府县（可选） |
| city | string | 城市（可选） |

**响应示例**：

```json
[
  {
    "storeId": "330155",
    "storeName": "蒲田店",
    "latitude": 35.556538,
    "longitude": 139.651388,
    "address": "东京都大田区蒲田5-XX-XX",
    "prefecture": "东京都",
    "city": "大田区"
  }
]
```

---

### 1.2 根据店铺ID获取店铺信息

**接口描述**：根据店铺ID获取特定店铺的详细信息

**请求方式**：`GET /api/stores/{storeId}`

**请求参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| storeId | string | 必需 | 店铺ID，长度 >= 1 字符 |

**返回响应**

HTTP 状态码：200

响应信息主体

| 参数名 | 类型 | 描述 |
|--------|------|------|
| storeId | string | 店铺ID |
| storeName | string | 店铺名称 |
| latitude | number | 纬度 |
| longitude | number | 经度 |
| address | string | 地址（可选） |
| prefecture | string | 都道府县（可选） |
| city | string | 城市（可选） |

**响应示例**：

```json
{
  "storeId": "330155",
  "storeName": "蒲田店",
  "latitude": 35.556538,
  "longitude": 139.651388,
  "address": "东京都大田区蒲田5-XX-XX",
  "prefecture": "东京都",
  "city": "大田区"
}
```

---

### 1.3 搜索店铺

**接口描述**：根据关键词搜索店铺，支持店铺ID、名称、地址、城市搜索

**请求方式**：`GET /api/stores/search`

**请求参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| q | string | 必需 | 搜索关键词，长度 >= 1 字符 |

**返回响应**

HTTP 状态码：200

响应信息主体

| 参数名 | 类型 | 描述 |
|--------|------|------|
| storeId | string | 店铺ID |
| storeName | string | 店铺名称 |
| latitude | number | 纬度 |
| longitude | number | 经度 |
| address | string | 地址（可选） |
| prefecture | string | 都道府县（可选） |
| city | string | 城市（可选） |

**响应示例**：

```json
[
  {
    "storeId": "330155",
    "storeName": "蒲田店",
    "latitude": 35.556538,
    "longitude": 139.651388,
    "address": "东京都大田区蒲田5-XX-XX",
    "prefecture": "东京都",
    "city": "大田区"
  }
]
```

---

## 预测报告接口

### 2.1 获取店铺预测报告

**接口描述**：获取指定店铺的月度销量预测报告，包含训练指标、历史数据和预测结果

**请求方式**：`GET /api/prediction/{storeId}`

**请求参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| storeId | string | 必需 | 店铺ID，长度 >= 1 字符 |

**返回响应**

HTTP 状态码：200

响应信息主体

**基础字段**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| shop_id | string | 店铺ID |
| shop_name | string | 店铺名称 |

**训练指标（train_metrics）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| train_metrics | object | 训练指标 |
| train_metrics.count | number | 样本数量 |
| train_metrics.qwk | number | 二次加权Kappa系数 |
| train_metrics.accuracy | number | 准确率 |
| train_metrics.mae | number | 平均绝对误差 |
| train_metrics.mape | number | 平均绝对百分比误差 |
| train_metrics.wmape | number | 加权平均绝对百分比误差 |

**初始预测指标（predict_initial_metrics）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| predict_initial_metrics | object | 初始预测指标 |
| predict_initial_metrics.count | number | 样本数量 |
| predict_initial_metrics.qwk | number | 二次加权Kappa系数 |
| predict_initial_metrics.accuracy | number | 准确率 |
| predict_initial_metrics.mae | number | 平均绝对误差 |
| predict_initial_metrics.mape | number | 平均绝对百分比误差 |
| predict_initial_metrics.wmape | number | 加权平均绝对百分比误差 |

**反思预测指标（predict_reflection_metrics）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| predict_reflection_metrics | object | 反思预测指标 |
| predict_reflection_metrics.count | number | 样本数量 |
| predict_reflection_metrics.qwk | number | 二次加权Kappa系数 |
| predict_reflection_metrics.accuracy | number | 准确率 |
| predict_reflection_metrics.mae | number | 平均绝对误差 |
| predict_reflection_metrics.mape | number | 平均绝对百分比误差 |
| predict_reflection_metrics.wmape | number | 加权平均绝对百分比误差 |

**训练结果（train_results）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| train_results | array | 训练结果数组 |
| train_results[].month | string | 当前月份，格式：YYYYMM |
| train_results[].next_month | string | 下一月份，格式：YYYYMM |
| train_results[].predicted_level | number | 预测等级 |
| train_results[].actual_level | number | 实际等级 |
| train_results[].error | number | 误差值 |
| train_results[].is_correct | boolean | 预测是否正确 |

**初始预测结果（predict_results_initial）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| predict_results_initial | array | 初始预测结果数组 |
| predict_results_initial[].month | string | 当前月份 |
| predict_results_initial[].next_month | string | 预测月份 |
| predict_results_initial[].predicted_level | number | 预测等级 |
| predict_results_initial[].reasoning | array | 推理过程数组 |
| predict_results_initial[].actual_level | number | 实际等级 |

**反思预测结果（predict_results_with_reflection）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| predict_results_with_reflection | array | 反思预测结果数组 |
| predict_results_with_reflection[].month | string | 当前月份 |
| predict_results_with_reflection[].next_month | string | 预测月份 |
| predict_results_with_reflection[].predicted_level | number | 预测等级 |
| predict_results_with_reflection[].reasoning | array | 推理过程数组 |
| predict_results_with_reflection[].actual_level | number | 实际等级 |
| predict_results_with_reflection[].raw_response | object | 原始响应对象 |
| predict_results_with_reflection[].raw_response.reasoning of the sales in the next month | array | 原始推理过程 |
| predict_results_with_reflection[].raw_response.next month | string | 下一月份 |
| predict_results_with_reflection[].raw_response.sales level in the next month | number | 下一月预测等级 |

**销量预测结果（predict_results_with_sales）**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| predict_results_with_sales | array | 销量预测结果数组 |
| predict_results_with_sales[].month | string | 当前月份 |
| predict_results_with_sales[].next_month | string | 预测月份 |
| predict_results_with_sales[].predicted_level | number | 预测等级 |
| predict_results_with_sales[].actual_level | number | 实际等级 |
| predict_results_with_sales[].predicted_sales | number | 预测销量（日元） |
| predict_results_with_sales[].actual_sales | number | 实际销量（日元） |
| predict_results_with_sales[].actual_sales_from_level | number | 从等级转换的实际销量（日元） |

**响应示例**：

```json
{
  "shop_id": "330155",
  "shop_name": "山陽下市店",
  "train_metrics": {
    "count": 23,
    "qwk": 0.5,
    "accuracy": 0.3043,
    "mae": 0.8696,
    "mape": 5.11,
    "wmape": 5.12
  },
  "predict_initial_metrics": {
    "count": 12,
    "qwk": 0.6214,
    "accuracy": 0.4167,
    "mae": 0.75,
    "mape": 4.38,
    "wmape": 4.39
  },
  "predict_reflection_metrics": {
    "count": 12,
    "qwk": 0.6638,
    "accuracy": 0.1667,
    "mae": 0.9167,
    "mape": 5.36,
    "wmape": 5.37
  },
  "train_results": [
    {
      "month": "202204",
      "next_month": "202204",
      "predicted_level": 17,
      "actual_level": 16,
      "error": 1,
      "is_correct": false
    }
  ],
  "predict_results_initial": [
    {
      "month": "202403",
      "next_month": "202404",
      "predicted_level": 16,
      "reasoning": [
        "Baseline: The current month (202403) sales level is 18—a very high starting point.",
        "Trend signal: Historical data indicates a downward trend, suggesting a likely decrease from the baseline."
      ],
      "actual_level": 16
    }
  ],
  "predict_results_with_reflection": [
    {
      "month": "202403",
      "next_month": "202404",
      "predicted_level": 17,
      "reasoning": [
        "Baseline: The current month (202403) sales level is 18—an exceptionally high starting point that provides strong momentum.",
        "Trend signal: Historical data indicates a downward trend, suggesting a gentle correction from the peak is likely, but not a collapse."
      ],
      "actual_level": 16,
      "raw_response": {
        "reasoning of the sales in the next month": [
          "Baseline: The current month (202403) sales level is 18—an exceptionally high starting point that provides strong momentum.",
          "Trend signal: Historical data indicates a downward trend, suggesting a gentle correction from the peak is likely, but not a collapse."
        ],
        "next month": "202404",
        "sales level in the next month": 17
      }
    }
  ],
  "predict_results_with_sales": [
    {
      "month": "202403",
      "next_month": "202404",
      "predicted_level": 17,
      "actual_level": 16,
      "predicted_sales": 7200000,
      "actual_sales": 6707772.0,
      "actual_sales_from_level": 6600000
    }
  ]
}
```

---

### 2.2 批量获取预测报告

**接口描述**：批量获取多个店铺的月度销量预测报告

**请求方式**：`POST /api/prediction/batch`

**请求参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| storeIds | array | 必需 | 店铺ID数组，长度 >= 1 |

**返回响应**

HTTP 状态码：200

响应信息主体

返回数组，每个元素包含与2.1接口相同的字段结构：

**基础字段**

| 参数名 | 类型 | 描述 |
|--------|------|------|
| shop_id | string | 店铺ID |
| shop_name | string | 店铺名称 |
| train_metrics | object | 训练指标 |
| predict_initial_metrics | object | 初始预测指标 |
| predict_reflection_metrics | object | 反思预测指标 |
| train_results | array | 训练结果数组 |
| predict_results_initial | array | 初始预测结果数组 |
| predict_results_with_reflection | array | 反思预测结果数组 |
| predict_results_with_sales | array | 销量预测结果数组 |

详细字段说明请参考2.1接口文档。

**响应示例**：

```json
[
  {
    "shop_id": "330155",
    "shop_name": "山陽下市店",
    "train_metrics": {
      "count": 23,
      "qwk": 0.5,
      "accuracy": 0.3043,
      "mae": 0.8696,
      "mape": 5.11,
      "wmape": 5.12
    },
    "predict_initial_metrics": {
      "count": 12,
      "qwk": 0.6214,
      "accuracy": 0.4167,
      "mae": 0.75,
      "mape": 4.38,
      "wmape": 4.39
    },
    "predict_reflection_metrics": {
      "count": 12,
      "qwk": 0.6638,
      "accuracy": 0.1667,
      "mae": 0.9167,
      "mape": 5.36,
      "wmape": 5.37
    },
    "train_results": [],
    "predict_results_initial": [],
    "predict_results_with_reflection": [],
    "predict_results_with_sales": []
  }
]
```

---

## 新店铺预测接口

### 3.1 新建店铺位置

**接口描述**：创建新的店铺位置并初始化特征信息

**请求方式**：`POST /api/new-stores`

**请求参数**

**characteristics（店铺特征）**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| population | number | 必需 | 人口数量 |
| storeLocation | string | 必需 | 店铺位置（住宅/商业/郊外/车站前） |
| storeType | string | 必需 | 店铺类型（1:建筑/2:路边） |
| complexFacilities | string | 必需 | 复合设施（有/无） |
| parkingAvailable | string | 必需 | 停车场有无（有/无） |
| storefrontArea | number | 必需 | 店面销售面积（平方米） |
| rent | number | 必需 | 房租（日元） |

**poiCounts（POI统计）**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| office | number | 必需 | 办公室数量 |
| industrialLogistics | number | 必需 | 工业与物流数量 |
| educationCulture | number | 必需 | 教育与文化数量 |
| tourism | number | 必需 | 旅游数量 |
| retailDining | number | 必需 | 零售和餐饮数量 |

**基础参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| latitude | number | 必需 | 纬度 |
| longitude | number | 必需 | 经度 |
| characteristics | object | 必需 | 店铺特征信息 |
| poiCounts | object | 必需 | POI统计信息 |

**返回响应**

HTTP 状态码：200

响应信息主体

| 参数名 | 类型 | 描述 |
|--------|------|------|
| positionId | string | 位置ID（自动生成） |
| latitude | number | 纬度 |
| longitude | number | 经度 |
| characteristics | object | 店铺特征信息 |
| poiCounts | object | POI统计信息 |
| similarStores | array | 相似店铺列表 |
| createdAt | string | 创建时间 |

**响应示例**：

```json
{
  "positionId": "pos_20240115_001",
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
  },
  "similarStores": [
    {
      "storeId": "330155",
      "similarity": 0.85
    }
  ],
  "createdAt": "2024-01-15T10:30:00Z"
}
```

---

### 3.2 生成新店铺预测

**接口描述**：为新店铺位置生成销量预测

**请求方式**：`POST /api/new-stores/{positionId}/predict`

**请求参数**

**路径参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| positionId | string | 必需 | 位置ID，长度 >= 1 字符 |

**请求体参数**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| characteristics | object | 必需 | 店铺特征信息 |
| poiCounts | object | 必需 | POI统计信息 |

**characteristics（店铺特征）**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| population | number | 必需 | 人口数量 |
| storeLocation | string | 必需 | 店铺位置 |
| storeType | string | 必需 | 店铺类型 |
| complexFacilities | string | 必需 | 复合设施 |
| parkingAvailable | string | 必需 | 停车场有无 |
| storefrontArea | number | 必需 | 店面销售面积 |
| rent | number | 必需 | 房租 |

**poiCounts（POI统计）**

| 参数名 | 类型 | 是否必填 | 描述 |
|--------|------|----------|------|
| office | number | 必需 | 办公室数量 |
| industrialLogistics | number | 必需 | 工业与物流数量 |
| educationCulture | number | 必需 | 教育与文化数量 |
| tourism | number | 必需 | 旅游数量 |
| retailDining | number | 必需 | 零售和餐饮数量 |

**返回响应**

HTTP 状态码：200

响应信息主体

| 参数名 | 类型 | 描述 |
|--------|------|------|
| positionId | string | 位置ID |
| predictedSales | array | 月度预测销量数组（12个月） |
| confidence | number | 预测置信度 |
| similarStoreIds | array | 使用的相似店铺ID |
| errorMetrics | object | 误差指标 |
| errorMetrics.mae | number | 平均绝对误差 |
| errorMetrics.mape | number | 平均绝对百分比误差 |
| errorMetrics.wmape | number | 加权平均绝对百分比误差 |
| monthlyData | array | 月度数据数组 |
| monthlyData[].month | string | 月份 |
| monthlyData[].predictionSales | number | 预测销量 |
| monthlyData[].actualSales | number | 实际销量（新店铺为null） |
| monthlyData[].reasoning | array | 推理过程 |
| finalPredictionSales | number | 排名第二的累积平均值 |
| generatedAt | string | 生成时间 |

**响应示例**：

```json
{
  "positionId": "pos_20240115_001",
  "predictedSales": [18000, 17500, 19000, 18500, 20000, 19500, 21000, 20500, 19000, 18500, 20000, 19500],
  "confidence": 0.82,
  "similarStoreIds": ["330155", "330090"],
  "errorMetrics": {
    "mae": 1623.45,
    "mape": 0.0856,
    "wmape": 0.0812
  },
  "monthlyData": [
    {
      "month": "202401",
      "predictionSales": 18000,
      "actualSales": null,
      "reasoning": ["基于相似店铺蒲田店的历史数据"]
    }
  ],
  "finalPredictionSales": 19250,
  "generatedAt": "2024-01-15T10:35:00Z"
}
```

---


```

---



---

## 附录

### 错误码说明

| HTTP状态码 | 描述 |
|-----------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 数据类型说明

| 类型 | 说明 |
|------|------|
| string | 字符串类型 |
| number | 数字类型 |
| array | 数组类型 |
| object | 对象类型 |
| boolean | 布尔类型 |

### 枚举值说明

**店铺位置（storeLocation）**
- 住宅
- 商业
- 郊外
- 车站前

**店铺类型（storeType）**
- 1: 建筑
- 2: 路边

**复合设施/停车场（complexFacilities/parkingAvailable）**
- 有
- 无
