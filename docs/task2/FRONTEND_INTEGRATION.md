# 前端集成指南

## API端点

```
POST http://your-server:8000/predict-store
```

## 请求格式

前端需要发送以下JSON格式:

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

## 字段映射说明

### 位置类型 (storeLocation)

前端值 → 后端处理:
- `"住宅"` / `"Residential"` → `"住宅"`
- `"商业"` / `"Commercial"` → `"商店街"`
- `"郊外"` / `"Suburban"` → `"郊外"`
- `"车站前"` / `"Station Front"` → `"駅前"`

### 店铺类型 (storeType)

前端值 → 后端处理:
- `"1"` / `"Building"` → `"ビルイン"` (建筑内)
- `"2"` / `"Roadside"` → `"ロードサイド"` (路边店)

### 布尔值字段

前端使用字符串:
- `"有"` → `true`
- `"无"` → `false`

## 响应格式

```json
{
  "new_store_id": "NS_20260311123456",
  "top1_prediction": 2350000,
  "top2_avg": 2280000,
  "top3_avg": 2210000,
  "top4_avg": 2180000,
  "top5_avg": 2150000,
  "similar_stores": [
    {
      "store_id": "40012",
      "store_name": "仙台駅東口店",
      "similarity_score": 0.95,
      "avg_sales": 5618357.222,
      "satellite_image_path": "images/historical/40012.png"
    }
  ],
  "reasoning": "基于地理位置和店铺属性的详细分析..."
}
```

## Vue3 前端示例代码

```javascript
// API调用函数
async function predictStoreSales(formData) {
  const requestData = {
    latitude: formData.latitude,
    longitude: formData.longitude,
    characteristics: {
      population: formData.characteristics.population,
      storeLocation: formData.characteristics.storeLocation,
      storeType: formData.characteristics.storeType,
      complexFacilities: formData.characteristics.complexFacilities,
      parkingAvailable: formData.characteristics.parkingAvailable,
      storefrontArea: formData.characteristics.storefrontArea,
      rent: formData.characteristics.rent
    },
    poiCounts: {
      office: formData.poiCounts.office,
      industrialLogistics: formData.poiCounts.industrialLogistics,
      educationCulture: formData.poiCounts.educationCulture,
      tourism: formData.poiCounts.tourism,
      retailDining: formData.poiCounts.retailDining
    }
  };

  try {
    const response = await fetch('http://your-server:8000/predict-store', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(requestData)
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const result = await response.json();
    return result;
  } catch (error) {
    console.error('预测失败:', error);
    throw error;
  }
}

// 使用示例
const result = await predictStoreSales(formData);
console.log('预测销售额:', result.top1_prediction);
console.log('相似店铺:', result.similar_stores);
```

## 错误处理

API可能返回的错误:

### 400 Bad Request
```json
{
  "detail": "字段验证失败"
}
```

### 500 Internal Server Error
```json
{
  "detail": "预测失败: 具体错误信息"
}
```

## 测试

使用提供的测试脚本:

```bash
python scripts/test_frontend_api.py
```

## CORS配置

后端已配置允许所有来源的跨域请求:

```python
allow_origins=["*"]
```

生产环境建议修改为具体的前端域名。

## 部署注意事项

1. 确保后端服务器地址正确
2. 检查防火墙是否开放8000端口
3. 生产环境建议使用HTTPS
4. 配置合适的超时时间（预测可能需要30-60秒）
