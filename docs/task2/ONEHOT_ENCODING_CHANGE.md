# 位置类型One-Hot编码改进

## 变更原因

原来的位置类型编码使用单一数值（0.1-1.0），这**隐含地假设**了位置类型之间存在"重要性"顺序关系：

```python
# 旧方案：单一数值编码
"駅前": 1.0      # 最高
"商店街": 0.9
"オフイス": 0.7
"郊外": 0.5
"住宅": 0.3      # 最低
```

**问题**：
1. 位置类型是**类别变量**，不应该有"大小"关系
2. 这个权重没有经过验证，是任意设定的
3. 会影响相似度计算，导致不合理的结果

## 新方案：One-Hot编码

将位置类型编码为5个独立的维度：

```python
# 新方案：One-Hot编码（5维）
位置类型顺序: [駅前, 商店街, オフイス, 郊外, 住宅]

"駅前"     → [1, 0, 0, 0, 0]
"商店街"   → [0, 1, 0, 0, 0]
"オフイス" → [0, 0, 1, 0, 0]
"郊外"     → [0, 0, 0, 1, 0]
"住宅"     → [0, 0, 0, 0, 1]
"other"    → [0, 0, 0, 0, 0]  # 未知类型
```

**优点**：
1. 不假设位置类型之间的顺序关系
2. 每个位置类型独立表示
3. 符合机器学习的标准做法
4. 相似度计算更合理

## 向量维度变化

### 旧方案（527维）

```
完整向量 = CLIP (512) + POI (10) + 店铺属性 (5)

店铺属性（5维）:
[0] 複合施設 (0/1)
[1] 駐車場 (0/1)
[2] 店面面积 (归一化)
[3] 租金 (归一化)
[4] 位置类型 (0.1-1.0)  ← 单一数值
```

### 新方案（531维）

```
完整向量 = CLIP (512) + POI (10) + 店铺属性 (9)

店铺属性（9维）:
[0] 複合施設 (0/1)
[1] 駐車場 (0/1)
[2] 店面面积 (归一化)
[3] 租金 (归一化)
[4] 位置类型_駅前 (0/1)      ← One-Hot编码
[5] 位置类型_商店街 (0/1)
[6] 位置类型_オフイス (0/1)
[7] 位置类型_郊外 (0/1)
[8] 位置类型_住宅 (0/1)
```

**维度增加**: 527 → 531（增加4维）

## 代码变更

### 1. prediction_service.py

```python
def extract_store_attributes(self, characteristics: dict) -> List[float]:
    """
    提取店铺属性特征（4维）+ 位置类型One-Hot（5维）= 9维
    """
    # 店铺属性（4维）
    attributes = [
        complex_value,
        parking_value,
        float(storefront_area) / 1000.0,
        float(rent) / 10000.0,
    ]
    
    # 位置类型One-Hot编码（5维）
    location_onehot = self._encode_location_type_onehot(store_location)
    
    # 合并：4维 + 5维 = 9维
    return attributes + location_onehot

def _encode_location_type_onehot(self, location: str) -> List[float]:
    """One-Hot编码位置类型（5维）"""
    location_types = ["駅前", "商店街", "オフイス", "郊外", "住宅"]
    
    # 前端英文到日文的映射
    location_map = {
        "Station Front": "駅前",
        "Shopping Street": "商店街",
        "Office": "オフイス",
        "Suburban": "郊外",
        "Residential": "住宅",
        # ... 其他映射
    }
    
    location_jp = location_map.get(location, None)
    
    # One-Hot编码
    encoding = [0.0] * 5
    if location_jp and location_jp in location_types:
        idx = location_types.index(location_jp)
        encoding[idx] = 1.0
    
    return encoding
```

### 2. build_vector_index.py

```python
def extract_store_attributes(df: pd.DataFrame) -> np.ndarray:
    """提取店铺属性（4维）+ 位置类型One-Hot（5维）= 9维"""
    attributes = []
    for idx, row in df.iterrows():
        # 店铺属性（4维）
        attr = [
            1.0 if complex_facilities else 0.0,
            1.0 if parking else 0.0,
            float(storefront_area) / 1000.0,
            float(rent) / 10000.0,
        ]
        
        # 位置类型One-Hot编码（5维）
        location_onehot = encode_location_type_onehot(location)
        
        # 合并
        attributes.append(attr + location_onehot)
    
    return np.array(attributes)

def encode_location_type_onehot(location: str) -> list:
    """One-Hot编码位置类型（5维）"""
    location_types = ["駅前", "商店街", "オフイス", "郊外", "住宅"]
    
    encoding = [0.0] * 5
    if location in location_types:
        idx = location_types.index(location)
        encoding[idx] = 1.0
    
    return encoding
```

## 前端输入映射

前端的位置类型选项会自动映射到One-Hot编码：

| 前端选项 | 日文 | One-Hot编码 |
|----------|------|-------------|
| Station Front | 駅前 | [1, 0, 0, 0, 0] |
| Shopping Street | 商店街 | [0, 1, 0, 0, 0] |
| Office | オフイス | [0, 0, 1, 0, 0] |
| Suburban | 郊外 | [0, 0, 0, 1, 0] |
| Residential | 住宅 | [0, 0, 0, 0, 1] |

## 重建索引

由于向量维度改变，**必须重新构建FAISS索引**：

```bash
# 重新构建索引
python scripts/build_vector_index.py
```

这会：
1. 重新生成531维向量（包含One-Hot编码）
2. 归一化向量
3. 构建新的FAISS索引
4. 保存元数据

## 影响

### 正面影响

1. **更合理的相似度计算**：
   - 相同位置类型的店铺相似度更高
   - 不同位置类型的店铺不会因为"权重"而产生偏差

2. **符合机器学习标准**：
   - One-Hot编码是处理类别变量的标准方法
   - 避免引入不合理的假设

3. **更容易解释**：
   - 每个位置类型独立表示
   - 不需要解释"为什么駅前是1.0，住宅是0.3"

### 需要注意

1. **索引必须重建**：旧索引（527维）不兼容新向量（531维）
2. **维度增加**：从527维增加到531维（增加4维）
3. **计算量略增**：向量维度增加，计算量略有增加（可忽略）

## 验证

重建索引后，可以验证：

```bash
# 检查向量维度
python -c "
import faiss
index = faiss.read_index('vector_db/faiss_index.faiss')
print(f'向量维度: {index.d}')  # 应该是531
"

# 测试预测
python scripts/test_task2_realtime.py
```

## 总结

✅ **改进点**：
- 从单一数值编码改为One-Hot编码
- 不再假设位置类型之间的顺序关系
- 更符合机器学习的标准做法

✅ **向量结构**：
- 旧：512 + 10 + 5 = 527维
- 新：512 + 10 + 9 = 531维（4维属性 + 5维One-Hot）

✅ **下一步**：
1. 重新构建FAISS索引
2. 重启API服务
3. 测试预测功能
