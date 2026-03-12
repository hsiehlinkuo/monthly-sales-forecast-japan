# 预测结果保存位置说明

## 概述

当前系统**不会自动保存预测结果到文件**，预测结果仅通过API响应返回给前端。

---

## 当前保存的内容

### 1. 卫星图像（已保存）

**保存位置**: `images/new_store/`

**文件命名**: `NS_YYYYMMDDHHMMSS.png`

**示例**:
```
images/new_store/
├── NS_20260312101520.png  # 2026年3月12日 10:15:20的预测
├── NS_20260311220716.png  # 2026年3月11日 22:07:16的预测
└── ...
```

**说明**:
- 每次预测都会下载并保存新店铺的卫星图
- 图片尺寸: 1280x1280像素
- 格式: PNG
- 用途: LLM视觉分析、后续查看

---

## 预测结果（仅返回，不保存）

### 返回的数据结构

```json
{
  "new_store_id": "NS_20260312101520",
  "top1_prediction": 7200000,
  "top2_avg": 6350000,
  "top3_avg": 6066667,
  "top4_avg": 6175000,
  "top5_avg": 6240000,
  "similar_stores": [
    {
      "store_id": "283069",
      "store_name": "香寺溝口店",
      "similarity_score": 0.470,
      "avg_sales": 7641000,
      "satellite_image_path": "data/raw/satellite/283069.png",
      "predicted_sales": 7200000
    },
    {
      "store_id": "271125",
      "store_name": "南港ポートタウン店",
      "similarity_score": 0.422,
      "avg_sales": 6039731,
      "satellite_image_path": "data/raw/satellite/271125.png",
      "predicted_sales": 5500000
    }
    // ... 其他3个相似店铺
  ],
  "reasoning": "[Rank 1] Based on 香寺溝口店: ... [Rank 2] Based on 南港ポートタウン店: ..."
}
```

### 数据说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `new_store_id` | string | 新店铺ID（时间戳格式） |
| `top1_prediction` | float | 基于最相似店铺的预测销售额 |
| `top2_avg` | float | 前2个店铺预测的平均值 |
| `top3_avg` | float | 前3个店铺预测的平均值 |
| `top4_avg` | float | 前4个店铺预测的平均值 |
| `top5_avg` | float | 前5个店铺预测的平均值 |
| `similar_stores` | array | Top 5相似店铺列表 |
| `reasoning` | string | LLM的推理过程 |

---

## 如何保存预测结果

如果需要保存预测结果，有以下几种方案：

### 方案1: 前端保存（推荐）

前端接收到API响应后，自行保存到数据库或文件。

**优点**:
- 前端可以控制保存逻辑
- 可以与用户账户关联
- 便于前端展示历史记录

**示例（前端代码）**:
```javascript
// 调用预测API
const response = await fetch('/api/v1/newstore/predict', {
  method: 'POST',
  body: JSON.stringify(requestData)
});

const result = await response.json();

// 保存到本地存储
localStorage.setItem(`prediction_${result.new_store_id}`, JSON.stringify(result));

// 或保存到数据库
await saveToDatabase(result);
```

---

### 方案2: 后端自动保存到JSON文件

修改`prediction_service.py`，在预测完成后自动保存结果。

**实现步骤**:

1. 创建保存目录:
```bash
mkdir -p predictions/results
```

2. 修改`prediction_service.py`的`predict()`方法:

```python
import json
from pathlib import Path

async def predict(self, request_data: dict) -> PredictionResult:
    # ... 现有预测逻辑 ...
    
    result = PredictionResult(
        new_store_id=store_id,
        top1_prediction=top1_pred,
        # ... 其他字段 ...
    )
    
    # 保存预测结果到JSON文件
    self._save_prediction_result(result, request_data)
    
    return result

def _save_prediction_result(self, result: PredictionResult, request_data: dict):
    """保存预测结果到JSON文件"""
    try:
        # 创建保存目录
        save_dir = Path("predictions/results")
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # 构建保存数据
        save_data = {
            "timestamp": datetime.now().isoformat(),
            "request": request_data,
            "result": result.dict()
        }
        
        # 保存到JSON文件
        save_path = save_dir / f"{result.new_store_id}.json"
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)
        
        print(f"  ✓ 预测结果已保存: {save_path}")
        
    except Exception as e:
        print(f"  ⚠ 保存预测结果失败: {e}")
        # 不影响主流程，继续返回结果
```

**保存的文件结构**:
```
predictions/results/
├── NS_20260312101520.json
├── NS_20260311220716.json
└── ...
```

**JSON文件内容示例**:
```json
{
  "timestamp": "2026-03-12T10:15:20.123456",
  "request": {
    "lat": 35.6812,
    "lon": 139.7671,
    "store_location": "郊外",
    "poi_counts": {
      "office": 15,
      "industrial_logistics": 3,
      "education_culture": 8,
      "tourism": 2,
      "retail_dining": 45
    }
  },
  "result": {
    "new_store_id": "NS_20260312101520",
    "top1_prediction": 7200000,
    "top2_avg": 6350000,
    "top3_avg": 6066667,
    "top4_avg": 6175000,
    "top5_avg": 6240000,
    "similar_stores": [...],
    "reasoning": "..."
  }
}
```

---

### 方案3: 保存到数据库

使用SQLite或PostgreSQL保存预测历史。

**数据库表结构**:

```sql
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_id VARCHAR(50) UNIQUE NOT NULL,
    timestamp DATETIME NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    store_location VARCHAR(50),
    top1_prediction FLOAT,
    top2_avg FLOAT,
    top3_avg FLOAT,
    top4_avg FLOAT,
    top5_avg FLOAT,
    reasoning TEXT,
    request_json TEXT,
    result_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE similar_stores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prediction_store_id VARCHAR(50) NOT NULL,
    rank INTEGER NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    store_name VARCHAR(100),
    similarity_score FLOAT,
    avg_sales FLOAT,
    predicted_sales FLOAT,
    FOREIGN KEY (prediction_store_id) REFERENCES predictions(store_id)
);
```

**实现示例**:
```python
import sqlite3

def save_to_database(self, result: PredictionResult, request_data: dict):
    """保存预测结果到数据库"""
    conn = sqlite3.connect('predictions.db')
    cursor = conn.cursor()
    
    # 保存主预测记录
    cursor.execute('''
        INSERT INTO predictions (
            store_id, timestamp, latitude, longitude, store_location,
            top1_prediction, top2_avg, top3_avg, top4_avg, top5_avg,
            reasoning, request_json, result_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        result.new_store_id,
        datetime.now(),
        request_data['lat'],
        request_data['lon'],
        request_data.get('store_location'),
        result.top1_prediction,
        result.top2_avg,
        result.top3_avg,
        result.top4_avg,
        result.top5_avg,
        result.reasoning,
        json.dumps(request_data),
        json.dumps(result.dict())
    ))
    
    # 保存相似店铺
    for rank, store in enumerate(result.similar_stores, 1):
        cursor.execute('''
            INSERT INTO similar_stores (
                prediction_store_id, rank, store_id, store_name,
                similarity_score, avg_sales, predicted_sales
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            result.new_store_id,
            rank,
            store.store_id,
            store.store_name,
            store.similarity_score,
            store.avg_sales,
            store.predicted_sales
        ))
    
    conn.commit()
    conn.close()
```

---

### 方案4: 添加历史查询API

创建新的API端点，允许查询历史预测记录。

**新增路由**:

```python
# api/routers/task2_newstore.py

@router.get("/predictions")
async def list_predictions(limit: int = 10, offset: int = 0):
    """获取预测历史列表"""
    # 从数据库或文件系统读取
    predictions = load_predictions_from_storage(limit, offset)
    return {
        "total": len(predictions),
        "predictions": predictions
    }

@router.get("/predictions/{store_id}")
async def get_prediction(store_id: str):
    """获取指定预测的详细信息"""
    # 从JSON文件读取
    prediction_file = Path(f"predictions/results/{store_id}.json")
    if not prediction_file.exists():
        raise HTTPException(status_code=404, detail="预测记录不存在")
    
    with open(prediction_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data
```

---

## 当前文件保存位置总结

| 内容 | 保存位置 | 是否保存 | 格式 |
|------|----------|----------|------|
| 卫星图像 | `images/new_store/` | ✅ 是 | PNG |
| 预测结果 | - | ❌ 否 | - |
| 请求数据 | - | ❌ 否 | - |
| LLM推理过程 | - | ❌ 否 | - |

---

## 推荐方案

根据不同需求，推荐以下方案：

1. **快速原型/演示**: 方案1（前端保存）
2. **简单后端存储**: 方案2（JSON文件）
3. **生产环境**: 方案3（数据库）+ 方案4（历史查询API）

---

## 实现建议

如果需要实现后端保存，建议按以下顺序：

1. **第一步**: 实现方案2（JSON文件保存）
   - 简单快速
   - 便于调试
   - 可以手动查看结果

2. **第二步**: 添加方案4（历史查询API）
   - 提供查询接口
   - 前端可以展示历史记录

3. **第三步**: 迁移到方案3（数据库）
   - 更好的查询性能
   - 支持复杂筛选
   - 适合大量数据

---

## 相关文件

- 预测服务: `task2_newstore_prediction/services/prediction_service.py`
- API路由: `api/routers/task2_newstore.py`
- 数据模型: `task2_newstore_prediction/models/store.py`
- 卫星图保存: `task2_newstore_prediction/services/satellite_service.py`

---

**最后更新**: 2026年3月12日
