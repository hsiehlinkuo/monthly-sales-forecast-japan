# 任务2：新店铺预测

## 功能概述

基于卫星图像和店铺特征的新店铺销量预测系统，通过以下流程实现：

1. **卫星图下载** - 使用Mapbox API下载指定位置的卫星图
2. **特征提取** - 使用SatCLIP模型提取卫星图特征向量
3. **相似店铺检索** - 通过FAISS向量数据库检索Top5相似店铺（相同店舗立地）
4. **LLM预测** - 基于相似店铺数据进行多轮预测

## API端点

### 预测新店铺销量

```
POST /api/v1/newstore/predict
```

请求格式：

```json
{
  "latitude": 35.689487,
  "longitude": 139.691706,
  "characteristics": {
    "population": 15000,
    "storeLocation": "商业",
    "storeType": "1",
    "complexFacilities": "有",
    "parkingAvailable": "无",
    "storefrontArea": 120,
    "rent": 350000
  },
  "poiCounts": {
    "office": 45,
    "industrialLogistics": 12,
    "educationCulture": 8,
    "tourism": 3,
    "retailDining": 120
  }
}
```

响应格式：

```json
{
  "predicted_sales": 5000000,
  "confidence": "high",
  "similar_stores": [
    {
      "store_id": "271122",
      "store_name": "示例店铺",
      "similarity_score": 0.95,
      "avg_sales": 4800000
    }
  ],
  "reasoning": "基于相似店铺的分析...",
  "satellite_image_path": "satellite_images/xxx.png"
}
```

### 健康检查

```
GET /api/v1/newstore/health
```

响应：

```json
{
  "status": "healthy",
  "faiss_loaded": true,
  "faiss_index_size": 354
}
```

### 获取候选店铺

```
GET /api/v1/newstore/candidate-stores/{store_location}
```

## 配置要求

在根目录的 `.env` 文件中配置以下环境变量：

```env
# Mapbox API Token (用于下载卫星图)
MAPBOX_TOKEN=your_mapbox_token_here

# OpenAI API配置 (用于LLM预测)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.gptsapi.net/v1

# FAISS索引路径
FAISS_INDEX_PATH=vector_db/faiss_index.faiss
METADATA_PATH=vector_db/store_metadata.csv
```

## FAISS索引构建

首次运行任务2前，需要构建FAISS向量索引：

```bash
python scripts/build_vector_index.py
```

这将：
1. 读取 `data/TotalStoreDataTable.xlsx` 中的所有店铺数据
2. 下载每个店铺位置的卫星图
3. 使用SatCLIP提取特征向量
4. 构建FAISS索引并保存到 `vector_db/`

注意：首次构建可能需要30-60分钟（354个店铺）

## 测试

运行测试脚本：

```bash
python scripts/test_task2_api.py
```

## 技术栈

- **Mapbox API** - 卫星图下载
- **SatCLIP** - 卫星图像特征提取
- **FAISS** - 向量相似度检索
- **OpenAI API** - LLM预测生成

## 故障排查

### 问题1：FAISS索引未加载

错误信息：`FAISS索引文件不存在`

解决方案：
```bash
python scripts/build_vector_index.py
```

### 问题2：Mapbox Token无效

错误信息：`MAPBOX_TOKEN 环境变量未设置`

解决方案：
1. 在 https://www.mapbox.com/ 注册账号
2. 获取API Token
3. 在 `.env` 文件中配置 `MAPBOX_TOKEN`

### 问题3：OpenAI API调用失败

错误信息：`OPENAI_API_KEY 环境变量未设置`

解决方案：
1. 确认 `.env` 文件中配置了 `OPENAI_API_KEY`
2. 检查API密钥是否有效
3. 确认 `OPENAI_BASE_URL` 配置正确

## 相关文档

- [动态生成预测报告说明](./动态生成预测报告说明.md)
- [部署文档](../../api/DEPLOYMENT.md)
- [项目总览](../../README.md)
