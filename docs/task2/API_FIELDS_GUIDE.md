# 新店铺预测API - 字段说明

## 请求参数说明

### store_location (店舗立地)
根据Excel数据，可选值为:
- `駅前` - 车站前 (43个店铺)
- `商店街` - 商店街 (26个店铺)
- `オフイス` - 办公区 (22个店铺)
- `郊外` - 郊区 (254个店铺)
- `住宅` - 住宅区 (9个店铺)

### store_type (店舗タイプ)
根据Excel数据，可选值为:
- `ロードサイド` - 路边店 (232个店铺)
- `ビルイン` - 建筑内店铺 (122个店铺)

### 其他参数
- `lat`: 纬度 (float)
- `lon`: 经度 (float)
- `population`: 人口数量 (int)
- `complex_facilities`: 是否有复合设施，值为 "Yes" 或 "No" (string)
- `parking`: 是否有停车场，值为 "Yes" 或 "No" (string)
- `storefront_area`: 店面面积，单位平方米 (float)
- `rent`: 租金（不含税），单位元 (float)

## 请求示例

### 示例1: 车站前建筑内店铺
```json
{
  "lat": 35.6812,
  "lon": 139.7671,
  "population": 51119667,
  "store_location": "駅前",
  "store_type": "ビルイン",
  "complex_facilities": "Yes",
  "parking": "No",
  "storefront_area": 120,
  "rent": 8000
}
```

### 示例2: 郊区路边店
```json
{
  "lat": 35.6895,
  "lon": 139.7000,
  "population": 13003488,
  "store_location": "郊外",
  "store_type": "ロードサイド",
  "complex_facilities": "No",
  "parking": "Yes",
  "storefront_area": 200,
  "rent": 5000
}
```

### 示例3: 商店街店铺
```json
{
  "lat": 35.7000,
  "lon": 139.7500,
  "population": 5142916,
  "store_location": "商店街",
  "store_type": "ビルイン",
  "complex_facilities": "No",
  "parking": "No",
  "storefront_area": 80,
  "rent": 6000
}
```

## 匹配逻辑

系统会基于以下特征进行相似店铺匹配:

1. **POI特征** (10维)
   - 办公、工业物流、教育、商业餐饮、商务游客等周边设施

2. **店铺属性** (5维)
   - 复合设施 ("Yes"=1 或 "No"=0)
   - 停车场 ("Yes"=1 或 "No"=0)
   - 店面面积 (归一化)
   - 租金 (归一化)
   - 位置类型编码 (駅前=1.0, 商店街=0.9, オフイス=0.7, 郊外=0.5, 住宅=0.3)

3. **图像特征** (512维) - 可选
   - 如果有卫星图，会使用CLIP生成的视觉特征

系统会找到最相似的5个历史店铺，并使用LLM分析预测新店铺的销售额。
