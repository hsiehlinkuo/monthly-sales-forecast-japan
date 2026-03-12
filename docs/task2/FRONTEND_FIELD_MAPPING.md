# 前端表单字段映射文档

根据前端截图，以下是完整的字段映射关系：

## 基本信息 (Basic Information)

| 前端字段 | 前端显示值 | 后端映射 | 说明 |
|---------|-----------|---------|------|
| Latitude | 35.657889 | latitude | 纬度（自动填充） |
| Longitude | 139.698721 | longitude | 经度（自动填充） |
| Population | 120 | population | 人口数量 |
| Store Location | Residential | storeLocation | 位置类型 |
| Store Type | Building | storeType | 店铺类型 |
| Complex Facilities | Yes | complexFacilities | 复合设施 |
| Parking Availability | Yes | parkingAvailable | 停车场 |
| Storefront Area | 230 | storefrontArea | 店面面积(㎡) |
| Rent (Excl. Tax) | 2430 | rent | 租金（不含税） |

## POI统计 (POI Counts)

| 前端字段 | 前端值 | 后端映射 |
|---------|-------|---------|
| Office | 222 | office |
| Industrial & Logistics | 2112 | industrialLogistics |
| Education & Culture | 23 | educationCulture |
| Tourism | 243 | tourism |
| Retail & Dining | 234 | retailDining |

## 字段值映射规则

### Store Location (位置类型)
```
前端 → 后端
"Residential" → "住宅"
"Commercial" → "商店街"
"Suburban" → "郊外"
"Station Front" → "駅前"
```

### Store Type (店铺类型)
```
前端 → 后端
"Building" → "ビルイン"
"Roadside" → "ロードサイド"
```

### 布尔值字段
```
前端 → 后端
"Yes" → true
"No" → false
```

## 完整请求示例

根据截图数据，前端会发送：

```json
{
  "latitude": 35.657889,
  "longitude": 139.698721,
  "characteristics": {
    "population": 120,
    "storeLocation": "Residential",
    "storeType": "Building",
    "complexFacilities": "Yes",
    "parkingAvailable": "Yes",
    "storefrontArea": 230,
    "rent": 2430
  },
  "poiCounts": {
    "office": 222,
    "industrialLogistics": 2112,
    "educationCulture": 23,
    "tourism": 243,
    "retailDining": 234
  }
}
```

后端转换后：

```python
{
  "lat": 35.657889,
  "lon": 139.698721,
  "population": 120,
  "store_location": "住宅",
  "store_type": "ビルイン",
  "complex_facilities": True,
  "parking": True,
  "storefront_area": 230.0,
  "rent": 2430.0,
  "poi_counts": {
    "office": 222,
    "industrial_logistics": 2112,
    "education_culture": 23,
    "tourism": 243,
    "retail_dining": 234
  }
}
```

## 注意事项

1. **Population值**: 前端显示120，这可能是人口密度或周边人口（单位：百人或千人），需要与前端确认单位
2. **Rent值**: 2430看起来偏低，可能是月租金（单位：万日元）或其他单位
3. **所有英文值**: 前端使用英文标签，后端需要转换为日文进行匹配
4. **POI数值**: 工业物流(2112)数值较大，需要确认是否合理

## 已更新的文件

- [converter.py](new_store_prediction/utils/converter.py) - 更新了英文值的映射和布尔值解析
