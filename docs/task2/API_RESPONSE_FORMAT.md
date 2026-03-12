# API响应格式说明

## 验证结果

✅ **API响应格式完全符合前端要求**

---

## API端点

```
POST /api/v1/newstore/predict
```

---

## 响应格式

### 完整JSON结构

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
    },
    {
      "store_id": "330169",
      "store_name": "東京渋谷店",
      "similarity_score": 0.422,
      "avg_sales": 489065.28,
      "satellite_image_path": "data/raw/satellite/330169.png",
      "predicted_sales": 509443.0
    },
    {
      "store_id": "330171",
      "store_name": "名古屋栄店",
      "similarity_score": 0.334,
      "avg_sales": 734726.5,
      "satellite_image_path": "data/raw/satellite/330171.png",
      "predicted_sales": 757450.0
    },
    {
      "store_id": "330176",
      "store_name": "京都四条店",
      "similarity_score": 0.315,
      "avg_sales": 614819.66,
      "satellite_image_path": "data/raw/satellite/330176.png",
      "predicted_sales": 627367.0
    },
    {
      "store_id": "330170",
      "store_name": "大阪梅田店",
      "similarity_score": 0.301,
      "avg_sales": 388298.79,
      "satellite_image_path": "data/raw/satellite/330170.png",
      "predicted_sales": 392221.0
    }
  ],
  "reasoning": "[Rank 1] Based on 仙台駅前店: ... [Rank 2] Based on 東京渋谷店: ..."
}
```

---

## 字段说明

### 顶层字段

| 字段名 | 类型 | 说明 | 示例值 |
|--------|------|------|--------|
| `new_store_id` | string | 新店铺ID（时间戳格式） | "NS_20260312101520" |
| `top1_prediction` | float | 基于最相似店铺的预测销售额 | 608710.0 |
| `top2_avg` | float | 前2个店铺预测的平均值 | 559076.5 |
| `top3_avg` | float | 前3个店铺预测的平均值 | 625201.0 |
| `top4_avg` | float | 前4个店铺预测的平均值 | 625742.5 |
| `top5_avg` | float | 前5个店铺预测的平均值 | 579038.2 |
| `similar_stores` | array | Top 5相似店铺列表 | [...] |
| `reasoning` | string | LLM的综合推理过程 | "..." |

### similar_stores数组元素

| 字段名 | 类型 | 说明 | 示例值 |
|--------|------|------|--------|
| `store_id` | string | 相似店铺ID | "330174" |
| `store_name` | string | 店铺名称 | "仙台駅前店" |
| `similarity_score` | float | 余弦相似度（0-1之间） | 0.470 |
| `avg_sales` | float | 历史平均销售额 | 578274.5 |
| `satellite_image_path` | string | 卫星图路径 | "data/raw/satellite/330174.png" |
| `predicted_sales` | float | LLM基于此店铺的预测值 | 608710.0 |

---

## 前端表格映射

### 表格列对应关系

| 前端列名 | API字段 | 数据来源 | 说明 |
|----------|---------|----------|------|
| RANK | - | 数组索引 | 1-based索引 (1, 2, 3, 4, 5) |
| STORE ID | `similar_stores[i].store_id` | 相似店铺ID | 例如: "330174" |
| STORE NAME | `similar_stores[i].store_name` | 店铺名称 | 例如: "仙台駅前店" |
| BASELINE | `similar_stores[i].avg_sales` | 历史平均销售额 | 例如: 578,274.5 |
| PREDICTION | `similar_stores[i].predicted_sales` | LLM预测值 | 例如: 608,710 |
| CUMULATIVE AVG | `top1_prediction`, `top2_avg`, ... | 累积平均值 | 例如: 608,710 |

### 前端渲染示例

```javascript
// 假设API返回的数据存储在 response 变量中
const tableData = response.similar_stores.map((store, index) => {
  const rank = index + 1;
  const cumulativeAvg = [
    response.top1_prediction,
    response.top2_avg,
    response.top3_avg,
    response.top4_avg,
    response.top5_avg
  ][index];
  
  return {
    rank: rank,
    storeId: store.store_id,
    storeName: store.store_name,
    baseline: store.avg_sales,
    prediction: store.predicted_sales,
    cumulativeAvg: cumulativeAvg
  };
});

// 渲染表格
tableData.forEach(row => {
  console.log(
    `${row.rank} | ${row.storeId} | ${row.storeName} | ` +
    `${row.baseline.toLocaleString()} | ${row.prediction.toLocaleString()} | ` +
    `${row.cumulativeAvg.toLocaleString()}`
  );
});
```

---

## CUMULATIVE AVG 计算逻辑

累积平均值是逐步累加计算的：

```
Rank 1: top1_prediction = predictions[0]
                        = 608,710

Rank 2: top2_avg = (predictions[0] + predictions[1]) / 2
                 = (608,710 + 509,443) / 2
                 = 559,076.5

Rank 3: top3_avg = (predictions[0] + predictions[1] + predictions[2]) / 3
                 = (608,710 + 509,443 + 757,450) / 3
                 = 625,201

Rank 4: top4_avg = (predictions[0] + ... + predictions[3]) / 4
                 = (608,710 + 509,443 + 757,450 + 627,367) / 4
                 = 625,742.5

Rank 5: top5_avg = (predictions[0] + ... + predictions[4]) / 5
                 = (608,710 + 509,443 + 757,450 + 627,367 + 392,221) / 5
                 = 579,038.2
```

这个计算逻辑在后端 `prediction_service.py` 中实现。

---

## 前端展示效果

基于API返回的数据，前端表格应该显示如下：

```
┌──────┬────────────┬──────────────┬─────────────┬─────────────┬───────────────┐
│ RANK │ STORE ID   │ STORE NAME   │ BASELINE    │ PREDICTION  │ CUMULATIVE    │
│      │            │              │             │             │ AVG           │
├──────┼────────────┼──────────────┼─────────────┼─────────────┼───────────────┤
│  1   │ 330174     │ 仙台駅前店    │ 578,274.5   │ 608,710     │ 608,710       │
│  2   │ 330169     │ 東京渋谷店    │ 489,065.28  │ 509,443     │ 559,076.5     │
│  3   │ 330171     │ 名古屋栄店    │ 734,726.5   │ 757,450     │ 625,201       │
│  4   │ 330176     │ 京都四条店    │ 614,819.66  │ 627,367     │ 625,742.5     │
│  5   │ 330170     │ 大阪梅田店    │ 388,298.79  │ 392,221     │ 579,038.2     │
└──────┴────────────┴──────────────┴─────────────┴─────────────┴───────────────┘
```

---

## 数据验证

### 验证脚本

运行以下命令验证API响应格式：

```bash
python scripts/test_api_response_format.py
```

### 验证结果

```
✓ API响应格式符合前端要求
✓ 所有必需字段完整
✓ CUMULATIVE AVG计算正确
✓ 前端可以直接使用此格式渲染表格
```

---

## 特殊情况处理

### 1. LLM预测失败

如果某个店铺的LLM预测失败，`predicted_sales` 可能为 `null`：

```json
{
  "store_id": "330174",
  "store_name": "仙台駅前店",
  "similarity_score": 0.470,
  "avg_sales": 578274.5,
  "satellite_image_path": "data/raw/satellite/330174.png",
  "predicted_sales": null  // LLM预测失败
}
```

**前端处理建议**:
- 显示为 "N/A" 或 "-"
- 使用 `avg_sales` 作为回退值
- 在CUMULATIVE AVG计算中跳过该值

### 2. 相似店铺不足5个

如果找到的相似店铺少于5个，`similar_stores` 数组长度会小于5：

```json
{
  "similar_stores": [
    // 只有3个店铺
  ]
}
```

**前端处理建议**:
- 显示实际找到的店铺数量
- 空行显示为 "N/A"
- CUMULATIVE AVG只计算到实际数量

---

## TypeScript类型定义

```typescript
interface SimilarStore {
  store_id: string;
  store_name: string;
  similarity_score: number;
  avg_sales: number;
  satellite_image_path: string;
  predicted_sales: number | null;
}

interface PredictionResult {
  new_store_id: string;
  top1_prediction: number;
  top2_avg: number;
  top3_avg: number;
  top4_avg: number;
  top5_avg: number;
  similar_stores: SimilarStore[];
  reasoning: string;
}
```

---

## 总结

✅ **API响应格式完全符合前端要求**

- 所有必需字段完整
- 数据类型正确
- CUMULATIVE AVG计算准确
- 前端可以直接使用，无需额外转换

**前端开发者可以放心使用此API！**

---

**最后更新**: 2026年3月12日
