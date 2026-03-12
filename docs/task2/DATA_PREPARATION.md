# 新店铺预测系统 - 数据准备说明

## 当前数据状态

已有数据（来自 `data/TotalStoreDataTable.xlsx`）:
- ✓ 354个历史店铺数据
- ✓ POI特征: 办公、工业物流、教育、商业餐饮、商务游客
- ✓ 店铺属性: 複合施設、駐車場有無、店頭売り場面積、家賃（税抜）、店舗立地
- ✓ 平均销售额数据

缺失数据:
- ✗ 店铺经纬度（latitude, longitude）
- ✗ 卫星图图片

## 快速启动（使用现有数据）

当前系统已配置为使用现有的POI和属性数据，可以直接构建索引:

```bash
# 1. 激活虚拟环境
source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 构建向量索引（使用POI+属性特征，暂不使用图像）
python scripts/build_vector_index.py
```

这将创建一个基于POI和店铺属性的FAISS索引（527维向量，其中图像部分为零向量占位符）。

## 完整功能启动（需要卫星图）

要启用完整的图像分析功能，需要:

### 步骤1: 添加经纬度数据

在 `data/TotalStoreDataTable.xlsx` 中添加两列:
- `latitude`: 店铺纬度
- `longitude`: 店铺经度

### 步骤2: 下载卫星图

修改 `scripts/build_vector_index.py` 第140行，取消注释:

```python
# 改为:
df = download_historical_images(df, satellite_service)
```

### 步骤3: 生成CLIP embeddings

修改 `scripts/build_vector_index.py` 第147行，取消注释:

```python
# 改为:
image_embeddings = generate_embeddings(df, clip_service)
```

### 步骤4: 重新构建索引

```bash
python scripts/build_vector_index.py
```

## 当前系统能力

即使没有卫星图，系统仍然可以:
- ✓ 基于POI特征（5维）进行相似度匹配
- ✓ 基于店铺属性（5维）进行相似度匹配
- ✓ 使用FAISS快速检索相似店铺
- ✓ 通过LLM分析店铺属性预测销量

添加卫星图后，系统将额外获得:
- ✓ 基于地理位置视觉特征（512维）的匹配
- ✓ LLM可视化分析周边环境
- ✓ 更准确的相似度计算

## 向量维度说明

当前配置（527维）:
- 图像embedding: 512维（暂时为零向量）
- POI特征: 10维（使用Excel中的5个POI列 + 5个占位符）
- 店铺属性: 5维（複合施設、駐車場、面積、家賃、立地）

## 测试系统

```bash
# 启动API服务
python -m new_store_prediction.main

# 在另一个终端测试
python scripts/test_prediction_api.py
```

注意: 没有卫星图时，LLM预测功能会受限，但基于属性的相似店铺检索仍然有效。
