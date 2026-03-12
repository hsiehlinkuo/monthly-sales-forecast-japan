# 任务2：新店铺预测 - 前后端数据映射文档

## 概述

本文档详细说明了前端输入表单与后端API之间的数据映射关系。

---

## Basic Information（基本信息）

### 1. Latitude（纬度）
- **前端**: 地图选点，不可手动输入
- **类型**: 浮点数
- **后端字段**: `lat`
- **示例**: `35.6762`

### 2. Longitude（经度）
- **前端**: 地图选点，不可手动输入
- **类型**: 浮点数
- **后端字段**: `lon`
- **示例**: `139.6503`

### 3. Population（人口）
- **前端**: 数字输入框
- **类型**: 整数
- **后端字段**: `population`
- **示例**: `50000`

### 4. Store Location（店铺位置类型）
- **前端**: 下拉选择
- **类型**: 字符串
- **后端字段**: `store_location`
- **选项映射**:
  | 前端选项 | 后端值 | 说明 |
  |---------|--------|------|
  | Residential | 住宅 | 住宅区 |
  | Commercial | 商店街 | 商业街 |
  | Suburban | 郊外 | 郊区 |
  | Station Front | 駅前 | 车站前 |

### 5. Store Type（店铺类型）
- **前端**: 下拉选择
- **类型**: 字符串
- **后端字段**: `store_type`
- **选项映射**:
  | 前端选项 | 后端值 | 说明 |
  |---------|--------|------|
  | Building | ビルイン | 建筑内店铺 |
  | Roadside | ロードサイド | 路边店铺 |

### 6. Complex Facilities（综合设施）
- **前端**: 下拉选择
- **类型**: 字符串
- **后端字段**: `complex_facilities`
- **选项映射**:
  | 前端选项 | 后端值 |
  |---------|--------|
  | Yes | Yes |
  | No | No |

### 7. Parking Availability（停车场）
- **前端**: 下拉选择
- **类型**: 字符串
- **后端字段**: `parking`
- **选项映射**:
  | 前端选项 | 后端值 |
  |---------|--------|
  | Yes | Yes |
  | No | No |

### 8. Storefront Area（店面面积）
- **前端**: 数字输入框
- **类型**: 浮点数
- **单位**: 平方米
- **后端字段**: `storefront_area`
- **示例**: `150.0`

### 9. Rent（租金）
- **前端**: 数字输入框
- **类型**: 浮点数
- **单位**: 日元（税前）
- **后端字段**: `rent`
- **示例**: `500000`

---

## POI Counts（周边设施统计）

### 1. Office（办公）
- **前端**: 数字输入框
- **类型**: 整数
- **后端字段**: `poi_counts.office`
- **示例**: `100`

### 2. Industrial & Logistics（工业物流）
- **前端**: 数字输入框
- **类型**: 整数
- **后端字段**: `poi_counts.industrial_logistics`
- **示例**: `20`

### 3. Education & Culture（教育文化）
- **前端**: 数字输入框
- **类型**: 整数
- **后端字段**: `poi_counts.education_culture`
- **示例**: `50`

### 4. Tourism（旅游）
- **前端**: 数字输入框
- **类型**: 整数
- **后端字段**: `poi_counts.tourism`
- **示例**: `30`

### 5. Retail & Dining（零售餐饮）
- **前端**: 数字输入框
- **类型**: 整数
- **后端字段**: `poi_counts.retail_dining`
- **示例**: `150`

---

## 完整示例

### 前端请求格式

```json
{
  "latitude": 35.6762,
  "longitude": 139.6503,
  "characteristics": {
    "population": 50000,
    "storeLocation": "Station Front",
    "storeType": "Building",
    "complexFacilities": "Yes",
    "parkingAvailable": "Yes",
    "storefrontArea": 150.0,
    "rent": 500000
  },
  "poiCounts": {
    "office": 100,
    "industrialLogistics": 20,
    "educationCulture": 50,
    "tourism": 30,
    "retailDining": 150
  }
}
```

### 后端处理格式

```json
{
  "lat": 35.6762,
  "lon": 139.6503,
  "population": 50000,
  "store_location": "駅前",
  "store_type": "ビルイン",
  "complex_facilities": "Yes",
  "parking": "Yes",
  "storefront_area": 150.0,
  "rent": 500000,
  "poi_counts": {
    "office": 100,
    "industrial_logistics": 20,
    "education_culture": 50,
    "tourism": 30,
    "retail_dining": 150
  }
}
```

---

## 数据验证规则

### 必填字段
- `latitude` (纬度)
- `longitude` (经度)
- `characteristics.population` (人口)
- `characteristics.storeLocation` (店铺位置)
- `characteristics.storeType` (店铺类型)
- `characteristics.complexFacilities` (综合设施)
- `characteristics.parkingAvailable` (停车场)
- `characteristics.storefrontArea` (店面面积)
- `characteristics.rent` (租金)

### 可选字段
- `poiCounts.*` (所有POI统计字段，默认为0)

### 数据范围
- `latitude`: -90 到 90
- `longitude`: -180 到 180
- `population`: >= 0
- `storefrontArea`: > 0
- `rent`: >= 0
- `poiCounts.*`: >= 0

---

## 错误处理

### 常见错误

1. **无效的Store Location**
   - 错误: `"storeLocation": "Downtown"`
   - 正确: `"storeLocation": "Commercial"`

2. **无效的Store Type**
   - 错误: `"storeType": "Mall"`
   - 正确: `"storeType": "Building"`

3. **无效的Yes/No值**
   - 错误: `"complexFacilities": "True"`
   - 正确: `"complexFacilities": "Yes"`

4. **缺少必填字段**
   - 错误: 缺少 `characteristics` 对象
   - 正确: 包含完整的 `characteristics` 对象

---

## 更新日志

- **2026-03-11**: 初始版本，完整定义前后端映射关系
