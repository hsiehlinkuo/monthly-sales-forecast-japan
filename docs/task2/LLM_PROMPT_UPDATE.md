# LLM Prompt更新说明

## 更新内容

已将LLM预测prompt更新为使用 `Prompt_2新店铺预测.docx` 中的专业prompt模板。

## 主要变更

### 1. 角色定位

**旧版本**：
```
你是一位专业的零售选址分析师。
```

**新版本**：
```
You are a senior store development and data analyst for Hokka Hokka Tei,
a major bento take-out chain in Japan. You have over 10 years of experience
in site selection, store performance analysis, and sales forecasting.
```

### 2. 输入格式

**新版本使用标准化的输入结构**：

```
<Inputs>
1. Analog baseline — context-similar store's monthly average sales
2. Context-similar store feature profile
3. New store feature profile (JSON object)
4. Satellite image around the context-similar store
5. Satellite image around the new store
</Inputs>
```

### 3. 特征映射

| 前端字段 | Prompt中的字段名 |
|---------|----------------|
| population | crowd flow around the store |
| store_location | store location category |
| store_type | store type / building form |
| complex_facilities | located in complex facility |
| parking_available | parking availability |
| storefront_area | sales floor area |
| rent | rent before tax |

### 4. POI聚合

POI数据按功能聚类：

```json
{
  "office-related POI count": office,
  "industrial and logistics POI count": industrial_logistics,
  "education and culture POI count": education_culture,
  "retail and dining POI count": retail_dining,
  "tourism and accommodation POI count": tourism
}
```

### 5. 输出格式

**旧版本**：
```json
{
  "top1_prediction": <数值>,
  "top2_avg": <数值>,
  "top3_avg": <数值>,
  "top4_avg": <数值>,
  "top5_avg": <数值>,
  "reasoning": "<详细的预测理由>"
}
```

**新版本**：
```json
{
  "reasoning for the monthly average sales of the new store": [
    "<sentence 1: one analytical perspective>",
    "<sentence 2: another analytical perspective>",
    "..."
  ],
  "predicted monthly average sales of the new store": <integer>
}
```

### 6. 推理要求

**新版本强调多维度分析**：
- 每句话对应一个分析视角
- 明确说明分析的是店铺或环境的哪个方面
- 使用英文输出
- 基于专业经验综合判断

## 代码变更

### 1. llm_service.py

**文件位置**：[llm_service.py:106-180](new_store_prediction/services/llm_service.py#L106-L180)

**主要修改**：
- `_build_prediction_prompt()` 方法完全重写
- 使用专业的Hokka Hokka Tei分析师角色
- 采用标准化的输入输出模板
- 添加详细的任务说明和约束条件

### 2. prediction_service.py

**文件位置**：[prediction_service.py:158-195](new_store_prediction/services/prediction_service.py#L158-L195)

**主要修改**：
- `_parse_llm_output()` 方法更新
- 支持新的JSON输出格式
- 自动转换为内部使用的格式
- 处理reasoning数组格式

## 示例对比

### 输入示例

**新店铺信息**：
```json
{
  "crowd flow around the store": 51119667,
  "store location category": "駅前",
  "store type / building form": "ビルイン",
  "located in complex facility": "Yes",
  "parking availability": "No",
  "sales floor area": 120,
  "rent before tax": 8000,
  "nearby POI counts by functional cluster": {
    "office-related POI count": 409,
    "industrial and logistics POI count": 520,
    "education and culture POI count": 154,
    "retail and dining POI count": 848,
    "tourism and accommodation POI count": 64
  }
}
```

### 输出示例

```json
{
  "reasoning for the monthly average sales of the new store": [
    "The new store is located in a 駅前 (station front) area with extremely high crowd flow (51,119,667), which is a strong positive indicator for sales potential.",
    "The satellite imagery shows dense urban development with excellent accessibility, similar to the reference store (仙台駅東口店) which has monthly sales of 5,618,357.",
    "The store is a ビルイン (in-building) type located in a complex facility, which typically benefits from shared foot traffic.",
    "The absence of parking is offset by the station-front location where customers primarily arrive by public transportation.",
    "The sales floor area of 120 sqm is adequate for a station-front location, and the rent of 8,000 is reasonable for this prime location.",
    "The POI structure shows strong retail and dining presence (848 POIs), indicating a vibrant commercial environment that supports high sales.",
    "Comparing with the reference store's similarity score of 0.92, the new store's location characteristics are highly comparable, suggesting similar performance potential."
  ],
  "predicted monthly average sales of the new store": 5800000
}
```

## 优势

1. **专业性更强**：使用真实的Hokka Hokka Tei分析师角色
2. **结构化输入**：标准化的特征描述，便于LLM理解
3. **多维度推理**：要求从多个角度分析，提高预测质量
4. **可解释性**：每句推理对应一个分析视角，便于理解
5. **约束明确**：明确禁止使用外部数据，确保预测基于给定信息

## 兼容性

- ✅ API接口保持不变
- ✅ 内部数据格式自动转换
- ✅ 前端无需修改
- ✅ 向后兼容旧版输出格式

## 相关文件

- [llm_service.py](new_store_prediction/services/llm_service.py) - LLM服务（已更新）
- [prediction_service.py](new_store_prediction/services/prediction_service.py) - 预测服务（已更新）
- [Prompt_2新店铺预测.docx](Prompt_2新店铺预测.docx) - 原始prompt文档
