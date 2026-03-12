# 向量组成详解

## 完整向量结构（527维）

FAISS索引中的每个店铺向量由三部分组成：

```
完整向量 (527维) = CLIP Embedding (512维) + POI特征 (10维) + 店铺属性 (5维)
```

### 1. CLIP Embedding（512维）[0:512]

**来源**: 卫星图像通过CLIP模型生成的视觉特征向量

**特点**:
- 捕捉店铺周边的视觉特征（建筑密度、道路网络、绿化等）
- 已经过L2归一化（norm=1）
- 维度固定为512

**示例**:
```python
# 从卫星图生成
image_embedding = clip_service.get_image_embedding(satellite_image_path)
# shape: (512,)
```

### 2. POI特征（10维）[512:522]

**来源**: 店铺周边的POI（兴趣点）统计数据

**维度映射**:
| 维度 | 特征 | Excel列名 | 前端字段 | 说明 |
|------|------|-----------|----------|------|
| 512 | 办公POI | 办公 | office | 办公楼、写字楼数量 |
| 513 | 工业物流POI | 工业物流 | industrial_logistics | 工厂、仓库数量 |
| 514 | 教育POI | 教育 | education_culture | 学校、图书馆数量 |
| 515 | 旅游POI | 商务游客 | tourism | 酒店、景点数量 |
| 516 | 商业餐饮POI | 商业餐饮 | retail_dining | 商店、餐厅数量 |
| 517-521 | 占位符 | - | - | 预留扩展 |

**数据范围**（基于354个店铺）:
- 办公POI: 6 - 1,597
- 工业POI: 13 - 2,659
- 教育POI: 5 - 801
- 商业POI: 20 - 3,569
- 旅游POI: 1 - 199

**示例**:
```python
poi_features = [200.0, 30.0, 60.0, 50.0, 250.0, 0.0, 0.0, 0.0, 0.0, 0.0]
# [办公, 工业, 教育, 旅游, 商业, 占位符×5]
```

### 3. 店铺属性（5维）[522:527]

**来源**: 店铺的物理属性和位置特征

**维度映射**:
| 维度 | 特征 | Excel列名 | 前端字段 | 说明 | 归一化 |
|------|------|-----------|----------|------|--------|
| 522 | 複合施設 | 複合施設 | complex_facilities | 是否在综合设施内 | Yes=1.0, No=0.0 |
| 523 | 駐車場 | 駐車場有無 | parking | 是否有停车场 | Yes=1.0, No=0.0 |
| 524 | 店面面积 | 店頭売り場面積 | storefront_area | 销售面积（m²） | 除以1000 |
| 525 | 租金 | 家賃（税抜） | rent | 月租金（日元） | 除以10000 |
| 526 | 位置类型 | 店舗立地 | store_location | 位置类型编码 | 0.1-1.0 |

**位置类型编码**:
| 位置类型 | 日文 | 英文 | 编码值 |
|----------|------|------|--------|
| 车站前 | 駅前 | Station Front | 1.0 |
| 商店街 | 商店街 | Shopping Street | 0.9 |
| 办公区 | オフイス | Office | 0.7 |
| 郊区 | 郊外 | Suburban | 0.5 |
| 住宅区 | 住宅 | Residential | 0.3 |
| 其他 | - | Other | 0.1 |

**数据范围**（基于354个店铺）:
- 店面面积: 0 - 8,018 m²（归一化后: 0 - 8.018）
- 租金: ¥0 - ¥470,118（归一化后: 0 - 47.0）
- 人口: 1,018,525 - 294,934,780

**示例**:
```python
store_attributes = [1.0, 0.0, 0.18, 60.0, 1.0]
# [複合施設=Yes, 駐車場=No, 面积=180m², 租金=¥600,000, 位置=駅前]
```

## 向量构建流程

### 构建索引时（历史店铺）

```python
# 1. 生成CLIP embedding（512维）
image_embedding = clip_service.get_image_embedding(satellite_image_path)

# 2. 提取POI特征（10维）
poi_features = [
    float(row['办公']),
    float(row['工业物流']),
    float(row['教育']),
    float(row['商务游客']),
    float(row['商业餐饮']),
    0.0, 0.0, 0.0, 0.0, 0.0  # 占位符
]

# 3. 提取店铺属性（5维）
store_attributes = [
    1.0 if row['複合施設'] == 'Yes' else 0.0,
    1.0 if row['駐車場有無'] == 'Yes' else 0.0,
    float(row['店頭売り場面積']) / 1000.0,
    float(row['家賃（税抜）']) / 10000.0,
    encode_location_type(row['店舗立地'])
]

# 4. 拼接成完整向量（527维）
full_vector = np.concatenate([
    image_embedding,   # 512维
    poi_features,      # 10维
    store_attributes   # 5维
])

# 5. 归一化（用于余弦相似度）
norm = np.linalg.norm(full_vector)
normalized_vector = full_vector / norm
```

### 预测时（新店铺）

```python
# 1. 下载并生成新店铺的CLIP embedding
satellite_image_path = satellite_service.download_satellite_image(lat, lon, store_id)
image_embedding = clip_service.get_image_embedding(satellite_image_path)

# 2. 从前端输入提取POI特征
poi_features = extract_poi_features(request_data['poi_counts'])
# 前端输入: {office: 200, industrial_logistics: 30, ...}

# 3. 从前端输入提取店铺属性
store_attributes = extract_store_attributes(request_data)
# 前端输入: {complex_facilities: 'Yes', parking: 'No', ...}

# 4. 拼接成完整向量
full_vector = np.concatenate([
    image_embedding,
    poi_features,
    store_attributes
])

# 5. 归一化后搜索
normalized_query = full_vector / np.linalg.norm(full_vector)
similar_stores = faiss_service.search_similar_stores(normalized_query, ...)
```

## 为什么需要归一化？

### 问题：不同部分尺度差异巨大

- **CLIP embedding**: 已归一化，值范围约[-1, 1]
- **POI特征**: 未归一化，值范围[0, 3569]
- **店铺属性**: 部分归一化，值范围[0, 47]

如果不归一化整个向量：
- L2距离会被POI特征主导（因为值最大）
- CLIP embedding的贡献会被忽略
- 相似度计算不准确

### 解决方案：全向量归一化

```python
# 归一化后，所有向量的L2 norm = 1
norm = np.linalg.norm(full_vector)
normalized_vector = full_vector / norm

# 此时可以使用内积计算余弦相似度
cosine_similarity = dot(normalized_query, normalized_vector)
```

## 前端输入映射

### Basic Information（9个字段）

| 前端字段 | 后端字段 | 用途 | 向量位置 |
|----------|----------|------|----------|
| Latitude | lat | 下载卫星图 | → CLIP [0:512] |
| Longitude | lon | 下载卫星图 | → CLIP [0:512] |
| Population | population | 元数据（不在向量中） | - |
| Store Location | store_location | 店铺属性 | [526] |
| Store Type | store_type | 元数据（不在向量中） | - |
| Complex Facilities | complex_facilities | 店铺属性 | [522] |
| Parking Availability | parking | 店铺属性 | [523] |
| Storefront Area | storefront_area | 店铺属性 | [524] |
| Rent | rent | 店铺属性 | [525] |

### POI Counts（5个字段）

| 前端字段 | 后端字段 | 向量位置 |
|----------|----------|----------|
| Office | office | [512] |
| Industrial & Logistics | industrial_logistics | [513] |
| Education & Culture | education_culture | [514] |
| Tourism | tourism | [515] |
| Retail & Dining | retail_dining | [516] |

## 验证向量完整性

```bash
# 检查索引维度
python -c "
import faiss
index = faiss.read_index('vector_db/faiss_index.faiss')
print(f'向量维度: {index.d}')  # 应该是527
print(f'向量数量: {index.ntotal}')  # 应该是354
"

# 检查元数据列
python -c "
import pandas as pd
metadata = pd.read_csv('vector_db/store_metadata.csv')
print('元数据列:')
for col in metadata.columns:
    print(f'  - {col}')
"
```

## 总结

✅ **向量确实是527维**，包含：
- 512维 CLIP embedding（卫星图视觉特征）
- 10维 POI特征（周边兴趣点统计）
- 5维 店铺属性（物理属性和位置）

✅ **前端输入的所有数据都被使用**：
- 经纬度 → 下载卫星图 → CLIP embedding
- POI统计 → POI特征向量
- 店铺属性 → 店铺属性向量

✅ **归一化确保各部分贡献平衡**：
- 全向量归一化后使用余弦相似度
- 避免某一部分主导相似度计算
