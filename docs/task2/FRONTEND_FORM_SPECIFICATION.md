# 前端表单字段完整规范

## 一、Basic Information（基本信息）

### 1. Latitude（纬度）
- **字段名**: `latitude`
- **类型**: `number` (float)
- **输入方式**: 自动填充（地图选点）
- **是否必填**: 是
- **示例**: `35.657889`

### 2. Longitude（经度）
- **字段名**: `longitude`
- **类型**: `number` (float)
- **输入方式**: 自动填充（地图选点）
- **是否必填**: 是
- **示例**: `139.698721`

### 3. Population（人口）
- **字段名**: `characteristics.population`
- **类型**: `number` (integer)
- **输入方式**: 手动输入数字
- **是否必填**: 是
- **示例**: `120`

### 4. Store Location（店铺位置）
- **字段名**: `characteristics.storeLocation`
- **类型**: `string`
- **输入方式**: 下拉选择
- **可选值**:
  - `"Residential"` - 住宅区
  - `"Commercial"` - 商业区
  - `"Suburban"` - 郊区
  - `"Station Front"` - 车站前
- **是否必填**: 是
- **示例**: `"Residential"`

### 5. Store Type（店铺类型）
- **字段名**: `characteristics.storeType`
- **类型**: `string`
- **输入方式**: 下拉选择
- **可选值**:
  - `"Building"` - 建筑内
  - `"Roadside"` - 路边店
- **是否必填**: 是
- **示例**: `"Building"`

### 6. Complex Facilities（复合设施）
- **字段名**: `characteristics.complexFacilities`
- **类型**: `string`
- **输入方式**: 下拉选择
- **可选值**:
  - `"Yes"` - 有
  - `"No"` - 无
- **是否必填**: 是
- **示例**: `"Yes"`

### 7. Parking Availability（停车场）
- **字段名**: `characteristics.parkingAvailable`
- **类型**: `string`
- **输入方式**: 下拉选择
- **可选值**:
  - `"Yes"` - 有
  - `"No"` - 无
- **是否必填**: 是
- **示例**: `"Yes"`

### 8. Storefront Area（店面面积）
- **字段名**: `characteristics.storefrontArea`
- **类型**: `number` (float)
- **输入方式**: 手动输入数字
- **单位**: 平方米 (㎡)
- **是否必填**: 是
- **示例**: `230`

### 9. Rent (Excl. Tax)（租金，不含税）
- **字段名**: `characteristics.rent`
- **类型**: `number` (float)
- **输入方式**: 手动输入数字
- **单位**: 元/月
- **是否必填**: 是
- **示例**: `2430`

---

## 二、POI Counts（周边POI统计）

### 1. Office（办公）
- **字段名**: `poiCounts.office`
- **类型**: `number` (integer)
- **输入方式**: 手动输入数字
- **是否必填**: 否（默认0）
- **示例**: `222`

### 2. Industrial & Logistics（工业物流）
- **字段名**: `poiCounts.industrialLogistics`
- **类型**: `number` (integer)
- **输入方式**: 手动输入数字
- **是否必填**: 否（默认0）
- **示例**: `2112`

### 3. Education & Culture（教育文化）
- **字段名**: `poiCounts.educationCulture`
- **类型**: `number` (integer)
- **输入方式**: 手动输入数字
- **是否必填**: 否（默认0）
- **示例**: `23`

### 4. Tourism（旅游）
- **字段名**: `poiCounts.tourism`
- **类型**: `number` (integer)
- **输入方式**: 手动输入数字
- **是否必填**: 否（默认0）
- **示例**: `243`

### 5. Retail & Dining（零售餐饮）
- **字段名**: `poiCounts.retailDining`
- **类型**: `number` (integer)
- **输入方式**: 手动输入数字
- **是否必填**: 否（默认0）
- **示例**: `234`

---

## 三、完整JSON请求格式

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

---

## 四、后端映射规则

### Store Location 映射
```
前端值 → 后端值
"Residential" → "住宅"
"Commercial" → "商店街"
"Suburban" → "郊外"
"Station Front" → "駅前"
```

### Store Type 映射
```
前端值 → 后端值
"Building" → "ビルイン"
"Roadside" → "ロードサイド"
```

### 布尔值映射
```
前端值 → 后端值
"Yes" → true
"No" → false
```

---

## 五、字段验证规则

### 必填字段
- `latitude` (自动填充)
- `longitude` (自动填充)
- `characteristics.population` (必须 > 0)
- `characteristics.storeLocation` (必须选择)
- `characteristics.storeType` (必须选择)
- `characteristics.complexFacilities` (必须选择)
- `characteristics.parkingAvailable` (必须选择)
- `characteristics.storefrontArea` (必须 > 0)
- `characteristics.rent` (必须 > 0)

### 可选字段
- `poiCounts.*` (所有POI字段，默认为0)

---

## 六、TypeScript类型定义（供前端参考）

```typescript
interface NewStoreRequest {
  latitude: number;
  longitude: number;
  characteristics: {
    population: number;
    storeLocation: "Residential" | "Commercial" | "Suburban" | "Station Front";
    storeType: "Building" | "Roadside";
    complexFacilities: "Yes" | "No";
    parkingAvailable: "Yes" | "No";
    storefrontArea: number;
    rent: number;
  };
  poiCounts: {
    office: number;
    industrialLogistics: number;
    educationCulture: number;
    tourism: number;
    retailDining: number;
  };
}
```

---

## 七、注意事项

1. **所有数字字段**: 前端应确保输入为有效数字
2. **下拉选择字段**: 必须使用规定的英文值（区分大小写）
3. **POI字段**: 如果用户未填写，前端应发送0而不是null或undefined
4. **经纬度**: 由地图选点自动生成，精度建议保留6位小数
5. **字段名大小写**: 严格遵循驼峰命名（camelCase）

---

## 八、API端点

```
POST http://your-server:8000/predict-store
Content-Type: application/json
```

响应格式见 [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md)
