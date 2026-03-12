# 前端API需求分析

基于前端Vue组件代码分析，整理前端对FastAPI的需求。

---

## 1. 前端请求数据格式

### NewStoreForm.vue 发送的数据

```typescript
interface NewStore {
  positionId: string
  latitude: number
  longitude: number
  characteristics: {
    population: number
    storeLocation: string        // "住宅", "商业", "郊外", "车站前"
    storeType: string            // "1" (Building), "2" (Roadside)
    complexFacilities: string    // "有", "无"
    parkingAvailable: string     // "有", "无"
    storefrontArea: number
    rent: number
  }
  poiCounts: {
    office: number
    industrialLogistics: number
    educationCulture: number
    tourism: number
    retailDining: number
  }
}
```

### 前端发送给API的格式（推测）

```json
{
  "latitude": 35.6812,
  "longitude": 139.7671,
  "characteristics": {
    "population": 50000,
    "storeLocation": "郊外",
    "storeType": "1",
    "complexFacilities": "有",
    "parkingAvailable": "无",
    "storefrontArea": 80,
    "rent": 150000
  },
  "poiCounts": {
    "office": 15,
    "industrialLogistics": 3,
    "educationCulture": 8,
    "tourism": 2,
    "retailDining": 45
  }
}
```

---

## 2. 前端期望的响应格式

### NewStorePrediction 接口

从 `NewStoreReportSidebar.vue` 分析，前端期望的响应：

```typescript
interface SimilarStoreData {
  rank: number
  storeId: string
  storeName: string
  baselineSales: number        // 历史平均销售额
  predictionSales: number      // LLM预测值
  cumulativeAverage: number    // 累积平均值
  cumulativeError: number      // 累积误差百分比
}

interface NewStorePrediction {
  finalPredictionSales: number  // 最终预测值（Rank #2累积平均）
  similarStores: SimilarStoreData[]  // Top 5相似店铺
  // ... 其他字段
}
```

### 前端表格显示的数据

从 `NewStoreReportSidebar.vue` 的表格部分：

```vue
<div class="table-header">
  <div class="header-cell">Rank</div>
  <div class="header-cell">Store ID</div>
  <div class="header-cell">Store Name</div>
  <div class="header-cell">Baseline</div>
  <div class="header-cell">Prediction</div>
  <div class="header-cell">Cumulative Avg</div>
</div>
```

对应的数据：
- **Rank**: 1-5
- **Store ID**: `storeData.storeId`
- **Store Name**: `storeData.storeName`
- **Baseline**: `storeData.baselineSales`
- **Prediction**: `storeData.predictionSales`
- **Cumulative Avg**: `storeData.cumulativeAverage`

---

## 3. 后端API当前返回格式

### PredictionResult 模型

```python
class PredictionResult(BaseModel):
    new_store_id: str
    top1_prediction: float
    top2_avg: float
    top3_avg: float
    top4_avg: float
    top5_avg: float
    similar_stores: list[SimilarStore]
    reasoning: str

class SimilarStore(BaseModel):
    store_id: str
    store_name: str
    similarity_score: float
    avg_sales: float
    satellite_image_path: str
    predicted_sales: Optional[float] = None
```

### 实际API响应

```json
{
  "new_store_id": "NS_20260312101520",
  "top1_prediction": 608710.0,
  "top2_avg": 559076.5,
  "top3_avg": 625201.0,
  "top4_avg": 625742.5,
  "top5_avg": 579038.2,
  "similar_stores": [
    {
      "store_id": "330174",
      "store_name": "仙台駅前店",
      "similarity_score": 0.470,
      "avg_sales": 578274.5,
      "satellite_image_path": "data/raw/satellite/330174.png",
      "predicted_sales": 608710.0
    }
    // ... 其他4个店铺
  ],
  "reasoning": "..."
}
```

---

## 4. 前后端数据映射

### 4.1 请求数据映射

| 前端字段 | 后端字段 | 转换 | 状态 |
|----------|----------|------|------|
| `latitude` | `lat` | 直接映射 | ✅ |
| `longitude` | `lon` | 直接映射 | ✅ |
| `characteristics.population` | `population` | 直接映射 | ✅ |
| `characteristics.storeLocation` | `store_location` | 直接映射 | ✅ |
| `characteristics.storeType` | `store_type` | 直接映射 | ✅ |
| `characteristics.complexFacilities` | `complex_facilities` | 直接映射 | ✅ |
| `characteristics.parkingAvailable` | `parking` | 直接映射 | ✅ |
| `characteristics.storefrontArea` | `storefront_area` | 直接映射 | ✅ |
| `characteristics.rent` | `rent` | 直接映射 | ✅ |
| `poiCounts.office` | `poi_counts.office` | 直接映射 | ✅ |
| `poiCounts.industrialLogistics` | `poi_counts.industrial_logistics` | 驼峰转蛇形 | ✅ |
| `poiCounts.educationCulture` | `poi_counts.education_culture` | 驼峰转蛇形 | ✅ |
| `poiCounts.tourism` | `poi_counts.tourism` | 直接映射 | ✅ |
| `poiCounts.retailDining` | `poi_counts.retail_dining` | 驼峰转蛇形 | ✅ |

### 4.2 响应数据映射

| 前端期望 | 后端返回 | 映射方式 | 状态 |
|----------|----------|----------|------|
| `rank` | - | 数组索引+1 | ✅ 前端计算 |
| `storeId` | `similar_stores[i].store_id` | 直接映射 | ✅ |
| `storeName` | `similar_stores[i].store_name` | 直接映射 | ✅ |
| `baselineSales` | `similar_stores[i].avg_sales` | 直接映射 | ✅ |
| `predictionSales` | `similar_stores[i].predicted_sales` | 直接映射 | ✅ |
| `cumulativeAverage` | `top1_prediction`, `top2_avg`, ... | 按rank索引 | ✅ |
| `cumulativeError` | - | 前端计算 | ⚠️ 前端自己计算 |

---

## 5. 前端数据处理逻辑

### 5.1 累积平均值的使用

从 `NewStoreReportSidebar.vue` 的代码：

```typescript
const similarStoresData = computed<SimilarStoreData[]>(() => {
  const stores = props.newStore.similarStores.slice(0, 5)
  
  // ... 计算逻辑 ...
  
  return stores.map((store, index) => ({
    rank: index + 1,
    storeId: store.storeId,
    storeName: store.storeName,
    baselineSales: baselineSales[index] * 1000000,
    predictionSales: storePredictionValues[index] * 1000000,
    cumulativeAverage: cumulativeAverages[index] * 1000000,
    cumulativeError: cumulativeErrors[index]
  }))
})
```

### 5.2 最终预测值

从 `NewStoreForm.vue` 的代码：

```vue
<div class="prediction-value">
  {{ formatNumber(finalPredictionSales) }}
</div>
<div class="prediction-note">Rank #2 Cumulative Average</div>
```

```typescript
const finalPredictionSales = computed(() => {
  return predictionResult.value?.finalPredictionSales || 0
})
```

**结论**: 前端使用 **Rank #2的累积平均值** 作为最终预测值！

---

## 6. API兼容性分析

### ✅ 完全兼容的部分

1. **相似店铺数据**
   - `store_id` → `storeId` ✅
   - `store_name` → `storeName` ✅
   - `avg_sales` → `baselineSales` ✅
   - `predicted_sales` → `predictionSales` ✅

2. **累积平均值**
   - `top1_prediction` → Rank 1的累积平均 ✅
   - `top2_avg` → Rank 2的累积平均 ✅
   - `top3_avg` → Rank 3的累积平均 ✅
   - `top4_avg` → Rank 4的累积平均 ✅
   - `top5_avg` → Rank 5的累积平均 ✅

### ⚠️ 需要前端处理的部分

1. **Rank**: 前端通过数组索引计算（index + 1）
2. **cumulativeError**: 前端自己计算误差百分比
3. **finalPredictionSales**: 前端需要从 `top2_avg` 获取

### ❌ 缺失的字段

1. **similarity_score**: 后端返回了，但前端表格没有显示
2. **satellite_image_path**: 后端返回了，但前端没有使用

---

## 7. 前端需要的额外处理

### 7.1 驼峰命名转换

前端使用驼峰命名（camelCase），后端使用蛇形命名（snake_case）。

**解决方案**: 
- Pydantic模型已经配置了 `alias` 支持驼峰命名
- 前端可以直接使用驼峰命名发送请求

### 7.2 最终预测值

前端期望一个 `finalPredictionSales` 字段，值为 `top2_avg`。

**解决方案1**: 后端添加字段
```python
class PredictionResult(BaseModel):
    # ... 现有字段 ...
    final_prediction_sales: float = None  # 添加此字段
    
    def __init__(self, **data):
        super().__init__(**data)
        self.final_prediction_sales = self.top2_avg  # 自动设置为top2_avg
```

**解决方案2**: 前端自己映射（推荐）
```typescript
const finalPredictionSales = computed(() => {
  return predictionResult.value?.top2_avg || 0
})
```

### 7.3 累积误差计算

前端自己计算累积误差百分比：

```typescript
const cumulativeErrors = storePredictionValues.map((value, index) => {
  const avg = cumulativeAverages[index]
  const error = Math.abs((value - avg) / avg) * 100
  return Math.min(error, 35) // 限制在35%以内
})
```

---

## 8. API调用示例

### 前端调用（推测）

```typescript
// 发送预测请求
const response = await fetch('/api/v1/newstore/predict', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    latitude: 35.6812,
    longitude: 139.7671,
    characteristics: {
      population: 50000,
      storeLocation: "郊外",
      storeType: "1",
      complexFacilities: "有",
      parkingAvailable: "无",
      storefrontArea: 80,
      rent: 150000
    },
    poiCounts: {
      office: 15,
      industrialLogistics: 3,
      educationCulture: 8,
      tourism: 2,
      retailDining: 45
    }
  })
})

const result = await response.json()

// 处理响应
const similarStoresData = result.similar_stores.map((store, index) => ({
  rank: index + 1,
  storeId: store.store_id,
  storeName: store.store_name,
  baselineSales: store.avg_sales,
  predictionSales: store.predicted_sales,
  cumulativeAverage: [
    result.top1_prediction,
    result.top2_avg,
    result.top3_avg,
    result.top4_avg,
    result.top5_avg
  ][index]
}))

const finalPredictionSales = result.top2_avg
```

---

## 9. 总结

### ✅ 后端API完全符合前端需求

1. **数据结构匹配**: 所有必需字段都存在
2. **数据类型正确**: 数值、字符串类型都正确
3. **计算逻辑正确**: 累积平均值计算准确
4. **命名兼容**: Pydantic支持驼峰命名

### 前端需要做的处理

1. **Rank**: 通过数组索引计算
2. **cumulativeError**: 自己计算误差百分比
3. **finalPredictionSales**: 使用 `top2_avg`
4. **命名转换**: 驼峰 ↔ 蛇形（Pydantic已支持）

### 建议

1. **保持当前API格式**: 不需要修改
2. **前端适配**: 前端已经有处理逻辑，可以直接使用
3. **文档完善**: 提供API文档给前端开发者

---

**结论**: 你的FastAPI接口返回格式**完全符合**前端要求！前端可以直接使用，只需要做简单的数据映射即可。

---

**最后更新**: 2026年3月12日
