# 相似度为0的问题修复

## 问题现象

预测结果中，所有相似店铺的相似度都显示为0.000：

```
相似店铺 (Top 5):
[1] 香寺溝口店
    相似度: 0.000  ← 应该是0.8-0.9之间
    历史销售额: ¥7,641,000
```

## 根本原因

### 1. 使用了错误的距离度量

原代码使用**L2距离**（欧几里得距离）：
```python
self.index = faiss.IndexFlatL2(dimension)  # L2距离
```

L2距离的问题：
- 对于高维向量（527维），L2距离值会非常大
- 例如：两个相似向量的L2距离可能是50-100
- 使用公式 `similarity = 1 / (1 + distance)` 会得到：
  - distance=50 → similarity=0.02
  - distance=100 → similarity=0.01
  - 显示为0.000（保留3位小数）

### 2. 向量归一化不一致

- **CLIP embedding**（512维）：已经归一化（在`clip_service.py`中）
- **POI特征**（10维）：未归一化，值范围0-500
- **店铺属性**（5维）：未归一化，值范围0-1

这导致向量的不同部分尺度差异巨大，L2距离主要受POI特征影响。

### 3. 余弦相似度更适合

对于文本、图像等语义向量，**余弦相似度**比L2距离更合适：
- 余弦相似度关注向量的方向，不受长度影响
- 范围是[-1, 1]，对于归一化向量通常是[0, 1]
- 更符合"相似度"的直观理解

## 解决方案

### 修改1: 构建索引时归一化向量

```python
def build_index(self, vectors: np.ndarray, metadata: pd.DataFrame):
    # 归一化向量（用于余弦相似度）
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    normalized_vectors = vectors / norms
    
    # 使用内积索引（对于归一化向量，内积等于余弦相似度）
    self.index = faiss.IndexFlatIP(dimension)  # IP = Inner Product
    self.index.add(normalized_vectors.astype('float32'))
```

### 修改2: 搜索时归一化查询向量

```python
def search_similar_stores(self, query_vector, ...):
    # 归一化查询向量
    query_norm = np.linalg.norm(query_vector)
    if query_norm == 0:
        query_norm = 1
    normalized_query = query_vector / query_norm
    
    # 搜索（返回的是余弦相似度）
    similarities, indices = self.index.search(normalized_query, k)
    
    # 直接使用余弦相似度作为相似度分数
    similarity_score = float(max(0.0, similarity))
```

### 修改3: 添加调试日志

```python
# 打印前5个余弦相似度值
print(f"前5个余弦相似度: {similarities[0][:5]}")

# 打印每个店铺的相似度
print(f"店铺 {store_name}: 余弦相似度={similarity:.3f}")
```

## 重新构建索引

由于索引结构改变（L2 → 内积），需要重新构建：

```bash
# 方法1: 使用脚本（推荐）
./scripts/rebuild_index_with_cosine.sh

# 方法2: 手动运行
python scripts/build_vector_index.py
```

脚本会：
1. 备份旧索引（`faiss_index.faiss.backup_l2`）
2. 重新构建索引（使用余弦相似度）
3. 保存新索引

## 预期结果

重新构建索引后，相似度应该显示正常的值：

```
相似店铺 (Top 5):
[1] 香寺溝口店
    相似度: 0.892  ← 正常的余弦相似度
    历史销售额: ¥7,641,000

[2] 松元店
    相似度: 0.875
    历史销售额: ¥7,832,516

[3] 南港ポートタウン店
    相似度: 0.863
    历史销售额: ¥6,039,731
```

## 技术细节

### L2距离 vs 余弦相似度

| 度量 | 公式 | 范围 | 特点 |
|------|------|------|------|
| L2距离 | `sqrt(sum((a-b)^2))` | [0, ∞) | 受向量长度影响 |
| 余弦相似度 | `dot(a,b) / (norm(a)*norm(b))` | [-1, 1] | 只关注方向 |

### FAISS索引类型

| 索引类型 | 度量 | 用途 |
|----------|------|------|
| `IndexFlatL2` | L2距离 | 欧几里得空间 |
| `IndexFlatIP` | 内积 | 余弦相似度（归一化向量） |

### 为什么内积等于余弦相似度？

对于归一化向量（norm=1）：
```
cosine_similarity(a, b) = dot(a, b) / (norm(a) * norm(b))
                        = dot(a, b) / (1 * 1)
                        = dot(a, b)
                        = inner_product(a, b)
```

## 相关文件

- `task2_newstore_prediction/services/faiss_service.py` - 修改索引构建和搜索
- `scripts/build_vector_index.py` - 构建索引脚本
- `scripts/rebuild_index_with_cosine.sh` - 重建索引脚本

## 参考资料

- [FAISS Wiki - Indexes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)
- [Cosine Similarity vs Euclidean Distance](https://cmry.github.io/notes/euclidean-v-cosine)
