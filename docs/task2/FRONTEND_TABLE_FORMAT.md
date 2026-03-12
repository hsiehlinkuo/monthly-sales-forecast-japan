# 前端展示格式更新

## 更新说明

已更新API返回格式，支持前端表格展示Top5相似店铺的详细预测信息。

## 前端展示格式

根据图片要求，前端需要展示以下表格：

| RANK | STORE ID | STORE NAME | BASELINE | PREDICTION | CUMULATIVE AVG |
|------|----------|------------|----------|------------|----------------|
| 1 | 330174 | 仙台駅前店 | 578,274.5 | 608,710 | 608,710 |
| 2 | 330169 | 東京渋谷店 | 489,065.28 | 509,443 | 559,076.5 |
| 3 | 330171 | 名古屋栄店 | 734,726.5 | 757,450 | 625,201 |
| 4 | 330176 | 京都四条店 | 614,819.66 | 627,367 | 625,742.5 |
| 5 | 330170 | 大阪梅田店 | 388,298.79 | 392,221 | 579,038.2 |

### 字段说明

- **RANK**: 相似度排名（1-5）
- **STORE ID**: 参考店铺ID
- **STORE NAME**: 参考店铺名称
- **BASELINE**: 参考店铺的真实历史销量（avg_sales）
- **PREDICTION**: 基于该参考店铺的LLM预测值
- **CUMULATIVE AVG**: 前N个店铺预测值的累积平均

### 累积平均计算

```
Rank 1: CUMULATIVE AVG = PREDICTION[1]
Rank 2: CUMULATIVE AVG = (PREDICTION[1] + PREDICTION[2]) / 2
Rank 3: CUMULATIVE AVG = (PREDICTION[1] + PREDICTION[2] + PREDICTION[3]) / 3
Rank 4: CUMULATIVE AVG = (PREDICTION[1] + ... + PREDICTION[4]) / 4
Rank 5: CUMULATIVE AVG = (PREDICTION[1] + ... + PREDICTION[5]) / 5
```

## API返回格式

### PredictionResult 结构

```json
{
  "new_store_id": "NS_20260311123456",
  "top1_prediction": 608710,
  "top2_avg": 559076.5,
  "top3_avg": 625201,
  "top4_avg": 625742.5,
  "top5_avg": 579038.2,
  "similar_stores": [
    {
      "store_id": "330174",
      "store_name": "仙台駅前店",
      "similarity_score": 0.92,
      "avg_sales": 578274.5,
      "satellite_image_path": "satellite_images/330174.png",
      "predicted_sales": 608710
    },
    {
      "store_id": "330169",
      "store_name": "東京渋谷店",
      "similarity_score": 0.88,
      "avg_sales": 489065.28,
      "satellite_image_path": "satellite_images/330169.png",
      "predicted_sales": 509443
    },
    {
      "store_id": "330171",
      "store_name": "名古屋栄店",
      "similarity_score": 0.85,
      "avg_sales": 734726.5,
      "satellite_image_path": "satellite_images/330171.png",
      "predicted_sales": 757450
    },
    {
      "store_id": "330176",
      "store_name": "京都四条店",
      "similarity_score": 0.83,
      "avg_sales": 614819.66,
      "satellite_image_path": "satellite_images/330176.png",
      "predicted_sales": 627367
    },
    {
      "store_id": "330170",
      "store_name": "大阪梅田店",
      "similarity_score": 0.81,
      "avg_sales": 388298.79,
      "satellite_image_path": "satellite_images/330170.png",
      "predicted_sales": 392221
    }
  ],
  "reasoning": "[Rank 1] Based on 仙台駅前店: ...\n\n[Rank 2] Based on 東京渋谷店: ..."
}
```

### 关键字段

#### similar_stores 数组

每个店铺包含：
- `store_id`: 店铺ID（对应STORE ID列）
- `store_name`: 店铺名称（对应STORE NAME列）
- `avg_sales`: 历史真实销量（对应BASELINE列）
- `predicted_sales`: 基于该店铺的LLM预测值（对应PREDICTION列）
- `similarity_score`: FAISS相似度分数
- `satellite_image_path`: 卫星图路径

#### top-K 平均值

- `top1_prediction`: 第1个店铺的预测值 = CUMULATIVE AVG (Rank 1)
- `top2_avg`: 前2个店铺预测的平均值 = CUMULATIVE AVG (Rank 2)
- `top3_avg`: 前3个店铺预测的平均值 = CUMULATIVE AVG (Rank 3)
- `top4_avg`: 前4个店铺预测的平均值 = CUMULATIVE AVG (Rank 4)
- `top5_avg`: 前5个店铺预测的平均值 = CUMULATIVE AVG (Rank 5)

## 前端实现示例

### React/Vue 表格组件

```typescript
interface SimilarStore {
  store_id: string;
  store_name: string;
  avg_sales: number;
  predicted_sales: number;
  similarity_score: number;
}

interface PredictionResult {
  top1_prediction: number;
  top2_avg: number;
  top3_avg: number;
  top4_avg: number;
  top5_avg: number;
  similar_stores: SimilarStore[];
}

function PredictionTable({ result }: { result: PredictionResult }) {
  const cumulativeAvgs = [
    result.top1_prediction,
    result.top2_avg,
    result.top3_avg,
    result.top4_avg,
    result.top5_avg
  ];

  return (
    <table>
      <thead>
        <tr>
          <th>RANK</th>
          <th>STORE ID</th>
          <th>STORE NAME</th>
          <th>BASELINE</th>
          <th>PREDICTION</th>
          <th>CUMULATIVE AVG</th>
        </tr>
      </thead>
      <tbody>
        {result.similar_stores.map((store, index) => (
          <tr key={store.store_id}>
            <td>{index + 1}</td>
            <td>{store.store_id}</td>
            <td>{store.store_name}</td>
            <td>{store.avg_sales.toLocaleString()}</td>
            <td>{store.predicted_sales?.toLocaleString() || 'N/A'}</td>
            <td>{cumulativeAvgs[index].toLocaleString()}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

### 数据处理

```typescript
// 从API响应构建表格数据
function buildTableData(apiResponse: PredictionResult) {
  const cumulativeAvgs = [
    apiResponse.top1_prediction,
    apiResponse.top2_avg,
    apiResponse.top3_avg,
    apiResponse.top4_avg,
    apiResponse.top5_avg
  ];

  return apiResponse.similar_stores.map((store, index) => ({
    rank: index + 1,
    storeId: store.store_id,
    storeName: store.store_name,
    baseline: store.avg_sales,
    prediction: store.predicted_sales,
    cumulativeAvg: cumulativeAvgs[index]
  }));
}
```

## 代码变更

### 1. models/store.py

**SimilarStore 模型**：
```python
class SimilarStore(BaseModel):
    store_id: str
    store_name: str
    similarity_score: float
    avg_sales: float
    satellite_image_path: str
    predicted_sales: Optional[float] = None  # 新增：LLM基于此店铺的预测值
```

### 2. services/prediction_service.py

**更新similar_stores的predicted_sales**：
```python
for i, pred in enumerate(llm_result["predictions"]):
    parsed = self._parse_llm_output(pred["prediction_text"])
    if parsed.get("top1_prediction"):
        # 更新对应的similar_store的predicted_sales
        similar_stores[i].predicted_sales = parsed["top1_prediction"]
```

**计算累积平均值**：
```python
# 计算累积平均值（Cumulative Average）
cumulative_predictions = []
for i in range(len(all_predictions)):
    # 计算前i+1个预测的平均值
    cumulative_avg = np.mean([p["predicted_sales"] for p in all_predictions[:i+1]])
    cumulative_predictions.append(cumulative_avg)

# Top-K平均值就是累积平均值
top1_pred = cumulative_predictions[0]  # Rank 1的CUMULATIVE AVG
top2_avg = cumulative_predictions[1]   # Rank 2的CUMULATIVE AVG
top3_avg = cumulative_predictions[2]   # Rank 3的CUMULATIVE AVG
top4_avg = cumulative_predictions[3]   # Rank 4的CUMULATIVE AVG
top5_avg = cumulative_predictions[4]   # Rank 5的CUMULATIVE AVG
```

## 示例数据流

### 输入

新店铺信息 + Top5相似店铺（FAISS检索）

### LLM预测（5轮）

```
Rank 1: 仙台駅前店 (Baseline: 578,274.5) → Prediction: 608,710
Rank 2: 東京渋谷店 (Baseline: 489,065.28) → Prediction: 509,443
Rank 3: 名古屋栄店 (Baseline: 734,726.5) → Prediction: 757,450
Rank 4: 京都四条店 (Baseline: 614,819.66) → Prediction: 627,367
Rank 5: 大阪梅田店 (Baseline: 388,298.79) → Prediction: 392,221
```

### 累积平均计算

```
Rank 1: 608,710
Rank 2: (608,710 + 509,443) / 2 = 559,076.5
Rank 3: (608,710 + 509,443 + 757,450) / 3 = 625,201
Rank 4: (608,710 + 509,443 + 757,450 + 627,367) / 4 = 625,742.5
Rank 5: (608,710 + 509,443 + 757,450 + 627,367 + 392,221) / 5 = 579,038.2
```

### API返回

```json
{
  "top1_prediction": 608710,
  "top2_avg": 559076.5,
  "top3_avg": 625201,
  "top4_avg": 625742.5,
  "top5_avg": 579038.2,
  "similar_stores": [
    {
      "store_id": "330174",
      "store_name": "仙台駅前店",
      "avg_sales": 578274.5,
      "predicted_sales": 608710
    },
    ...
  ]
}
```

### 前端展示

直接使用`similar_stores`数组和`top*_avg`字段构建表格。

## 优势

1. **完整数据**：每个参考店铺都有独立的预测值
2. **累积平均**：展示预测的收敛过程
3. **可追溯**：可以看到每个参考店铺的贡献
4. **灵活展示**：前端可以选择展示部分或全部数据

## 相关文件

- [store.py](new_store_prediction/models/store.py) - 数据模型（已更新）
- [prediction_service.py](new_store_prediction/services/prediction_service.py) - 预测服务（已更新）
- [TOP5_MULTI_ROUND_PREDICTION.md](TOP5_MULTI_ROUND_PREDICTION.md) - 多轮预测架构
