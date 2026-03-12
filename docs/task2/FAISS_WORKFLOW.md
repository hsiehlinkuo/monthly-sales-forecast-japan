# FAISS工作流程详解

## 整体架构

系统使用 **SatCLIP → FAISS → LLM** 三阶段流程进行新店铺销售预测：

```
新店铺信息 → SatCLIP特征提取 → FAISS相似度检索 → LLM智能预测 → 销售预测结果
```

## 完整工作流程

### 阶段1: 特征提取（SatCLIP）

**输入**：
- 新店铺经纬度
- 店铺属性（位置类型、店铺类型、面积、租金等）
- POI数据（周边设施统计）

**处理**：
1. 下载新店铺位置的卫星图（Mapbox API）
2. 使用SatCLIP提取图像特征（512维）
3. 提取POI特征（10维）
4. 提取店铺属性特征（5维）

**输出**：
```python
# 527维特征向量
full_vector = [
    image_embedding,    # 512维 - 卫星图视觉特征
    poi_features,       # 10维  - 周边设施特征
    store_attributes    # 5维   - 店铺属性特征
]
```

**代码位置**：[prediction_service.py:123-135](new_store_prediction/services/prediction_service.py#L123-L135)

---

### 阶段2: 相似度检索（FAISS）

#### 什么是FAISS？

**FAISS** (Facebook AI Similarity Search) 是Meta开源的高效向量相似度检索库。

**核心功能**：
- 在百万级向量中快速找到最相似的K个向量
- 支持GPU加速
- 内存高效

#### FAISS工作原理

```
┌─────────────────────────────────────────────────────────┐
│                    FAISS索引库                           │
│  ┌──────────────────────────────────────────────────┐  │
│  │ 店铺1: [0.23, 0.45, ..., 0.89] → 销量: 5,618,357 │  │
│  │ 店铺2: [0.12, 0.78, ..., 0.34] → 销量: 6,257,073 │  │
│  │ 店铺3: [0.56, 0.23, ..., 0.67] → 销量: 3,935,399 │  │
│  │ ...                                               │  │
│  │ 店铺354: [0.89, 0.12, ..., 0.45] → 销量: 5,447,116│ │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                          ↓
              新店铺向量: [0.25, 0.43, ..., 0.88]
                          ↓
                    计算L2距离
                          ↓
              返回Top-5最相似店铺
```

#### 距离计算

FAISS使用**L2距离**（欧几里得距离）：

```python
# L2距离公式
distance = sqrt(sum((vector1[i] - vector2[i])^2 for i in range(527)))

# 转换为相似度分数（0-1之间）
similarity_score = 1 / (1 + distance)
```

**距离越小 → 相似度越高**

#### FAISS索引类型

当前使用：`IndexFlatL2` - 暴力搜索，精确但较慢

```python
# faiss_service.py:45
self.index = faiss.IndexFlatL2(dimension=527)
```

**其他可选索引**：
- `IndexIVFFlat` - 倒排索引，快速但略损失精度
- `IndexHNSW` - 图索引，速度和精度平衡
- `IndexPQ` - 乘积量化，极致压缩

#### FAISS检索过程

**代码位置**：[faiss_service.py:55-87](new_store_prediction/services/faiss_service.py#L55-L87)

```python
def search_similar_stores(self, query_vector: np.ndarray, k: int = 5):
    """
    1. 输入：527维查询向量
    2. FAISS搜索：找到距离最近的k个向量
    3. 输出：Top-K相似店铺及其元数据
    """
    # 搜索
    distances, indices = self.index.search(query_vector, k=5)

    # 获取店铺元数据
    for distance, idx in zip(distances[0], indices[0]):
        store_info = self.metadata.iloc[idx]
        # 返回：店铺ID、名称、销量、卫星图路径、相似度分数
```

**输出示例**：
```python
[
    SimilarStore(
        store_id="40012",
        store_name="仙台駅東口店",
        similarity_score=0.92,  # 高相似度
        avg_sales=5618357.22,
        satellite_image_path="satellite_images/40012.png"
    ),
    SimilarStore(
        store_id="40015",
        store_name="仙台荒井西店",
        similarity_score=0.88,
        avg_sales=6257073.72,
        satellite_image_path="satellite_images/40015.png"
    ),
    # ... Top-5
]
```

---

### 阶段3: 智能预测（LLM）

#### 为什么需要LLM？

FAISS只能找到相似店铺，但不能：
- 理解地理位置的细微差异
- 分析卫星图的视觉特征
- 综合多维度信息做出判断

**LLM的作用**：
1. 视觉分析：对比新店铺和参考店铺的卫星图
2. 特征理解：理解位置类型、周边环境对销售的影响
3. 智能推理：综合所有信息给出预测和理由

#### LLM输入

**代码位置**：[llm_service.py:27-104](new_store_prediction/services/llm_service.py#L27-L104)

```python
# 多模态输入
content = [
    {"type": "text", "text": "新店铺卫星图:"},
    {"type": "image_url", "image_url": "data:image/png;base64,..."},  # 新店铺
    {"type": "text", "text": "参考店铺1: 仙台駅東口店 (销量: 5,618,357)"},
    {"type": "image_url", "image_url": "data:image/png;base64,..."},  # 参考店铺1
    # ... 参考店铺2-5
    {"type": "text", "text": "任务说明和店铺属性..."}
]
```

#### LLM Prompt结构

```
你是一位专业的零售选址分析师。

**新店铺属性：**
- 位置类型: 駅前
- 店铺类型: ビルイン
- 复合设施: 是
- 停车场: 无
- 店面面积: 120 平方米
- 租金: 8000 元

**参考店铺信息：**
1. 仙台駅東口店 - 历史平均销量: 5618357 元 (相似度: 0.92)
2. 仙台荒井西店 - 历史平均销量: 6257074 元 (相似度: 0.88)
...

**任务要求：**
1. 分析新店铺卫星图的地理位置特征
2. 对比参考店铺的卫星图，找出相似点和差异点
3. 综合考虑店铺属性和地理位置，预测月度销售额
4. 给出Top1、Top2平均、Top3平均、Top4平均、Top5平均的预测值
5. 说明预测理由
```

#### LLM输出

```json
{
  "top1_prediction": 5800000,
  "top2_avg": 5937715,
  "top3_avg": 5936843,
  "top4_avg": 5804619,
  "top5_avg": 5793331,
  "reasoning": "新店铺位于车站前，与参考店铺1（仙台駅東口店）地理位置高度相似。卫星图显示周边建筑密集，交通便利。虽然没有停车场，但车站前位置的人流量可以弥补。综合考虑，预测销量略高于参考店铺1。"
}
```

---

## 完整代码流程

**主流程**：[prediction_service.py:105-156](new_store_prediction/services/prediction_service.py#L105-L156)

```python
async def predict(self, request_data: dict) -> PredictionResult:
    # 1. 生成店铺ID
    store_id = self.generate_store_id()

    # 2. 下载卫星图
    satellite_image_path = self.satellite_service.download_satellite_image(
        request_data["lat"], request_data["lon"], store_id
    )

    # 3. SatCLIP提取图像特征（512维）
    image_embedding = self.clip_service.get_image_embedding(satellite_image_path)

    # 4. 提取POI特征（10维）和店铺属性（5维）
    poi_features = self.extract_poi_features(request_data.get("poi_counts", {}))
    store_attributes = self.extract_store_attributes(request_data)

    # 5. 构建完整向量（527维）
    full_vector = np.concatenate([
        image_embedding,    # 512维
        poi_features,       # 10维
        store_attributes    # 5维
    ])

    # 6. FAISS搜索Top-5相似店铺
    similar_stores = self.faiss_service.search_similar_stores(full_vector, k=5)

    # 7. LLM智能预测
    llm_result = self.llm_service.predict_sales(
        new_store_image=satellite_image_path,
        new_store_attrs=request_data,
        similar_stores=similar_stores
    )

    # 8. 解析LLM输出
    prediction_data = self._parse_llm_output(llm_result["prediction_text"])

    # 9. 返回预测结果
    return PredictionResult(
        new_store_id=store_id,
        top1_prediction=prediction_data.get("top1_prediction"),
        top2_avg=prediction_data.get("top2_avg"),
        top3_avg=prediction_data.get("top3_avg"),
        top4_avg=prediction_data.get("top4_avg"),
        top5_avg=prediction_data.get("top5_avg"),
        similar_stores=similar_stores,
        reasoning=prediction_data.get("reasoning")
    )
```

---

## FAISS索引构建

### 离线构建流程

**目的**：将所有历史店铺的特征向量预先存入FAISS索引

```python
# 伪代码
for each store in historical_stores:
    # 1. 下载卫星图
    image = download_satellite_image(store.lat, store.lon)

    # 2. SatCLIP提取特征
    image_embedding = satclip.encode(image)  # 512维

    # 3. 提取POI和属性特征
    poi_features = extract_poi(store)        # 10维
    store_attrs = extract_attributes(store)  # 5维

    # 4. 拼接为527维向量
    vector = concat(image_embedding, poi_features, store_attrs)

    # 5. 添加到FAISS索引
    faiss_index.add(vector)

# 6. 保存索引和元数据
faiss.write_index(index, "faiss_index.faiss")
metadata.to_csv("store_metadata.csv")
```

### 索引文件结构

```
vector_db/
├── faiss_index.faiss          # FAISS索引文件（二进制）
└── store_metadata.csv         # 店铺元数据
    ├── store_id               # 店铺ID
    ├── store_name             # 店铺名称
    ├── avg_sales              # 平均销量
    └── satellite_image_path   # 卫星图路径
```

---

## 性能优化

### 当前性能

- **索引大小**：354个店铺 × 527维 × 4字节 ≈ 750KB
- **搜索速度**：~1-5ms（CPU）
- **内存占用**：~10MB

### 优化建议

#### 1. 使用IVF索引（适合>10,000店铺）

```python
# 替换 IndexFlatL2
quantizer = faiss.IndexFlatL2(dimension)
index = faiss.IndexIVFFlat(quantizer, dimension, nlist=100)
index.train(vectors)  # 需要训练
index.add(vectors)
```

#### 2. GPU加速（适合>100,000店铺）

```python
import faiss
res = faiss.StandardGpuResources()
index_gpu = faiss.index_cpu_to_gpu(res, 0, index_cpu)
```

#### 3. 乘积量化压缩（适合内存受限）

```python
# 将527维压缩到64字节
index = faiss.IndexPQ(dimension, 64, 8)
```

---

## 为什么这个架构有效？

### 1. SatCLIP：专业的视觉特征提取
- 理解卫星图的地理空间特征
- 捕捉建筑密度、道路网络、土地利用

### 2. FAISS：高效的相似度检索
- 快速找到最相似的历史店铺
- 提供可靠的参考基准

### 3. LLM：智能的综合判断
- 理解视觉和文本信息
- 分析细微差异
- 给出合理的预测和解释

### 协同效应

```
SatCLIP（特征提取） + FAISS（快速检索） + LLM（智能推理）
= 准确、快速、可解释的销售预测系统
```

---

## 相关文件

- [faiss_service.py](new_store_prediction/services/faiss_service.py) - FAISS检索服务
- [clip_service.py](new_store_prediction/services/clip_service.py) - SatCLIP特征提取
- [llm_service.py](new_store_prediction/services/llm_service.py) - LLM预测服务
- [prediction_service.py](new_store_prediction/services/prediction_service.py) - 主预测流程
- [SATCLIP_MIGRATION.md](SATCLIP_MIGRATION.md) - SatCLIP迁移说明
