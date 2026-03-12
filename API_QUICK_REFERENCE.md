# API 快速参考指南

## 🚀 快速开始

### 启动服务
```bash
./start_api_extended_timeout.sh
```

### 基础信息
- **服务地址**: http://localhost:8000
- **在线文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

---

## 📌 任务1：月度销量预测

### 1. 获取店铺列表
```bash
GET /api/v1/monthly/stores
```

### 2. 搜索店铺
```bash
GET /api/v1/monthly/stores/search?q=布施
```

### 3. 获取预测报告
```bash
GET /api/v1/monthly/prediction/{store_id}
```

### 4. 异步生成报告（推荐）
```bash
# 步骤1: 触发生成
POST /api/v1/monthly/prediction/{store_id}/generate

# 步骤2: 轮询状态（每10秒）
GET /api/v1/monthly/prediction/{store_id}/status

# 步骤3: 获取报告
GET /api/v1/monthly/prediction/{store_id}
```

### 5. 批量预测
```bash
POST /api/v1/monthly/prediction/batch
Content-Type: application/json

{
  "storeIds": ["330155", "271122"]
}
```

---

## 📌 任务2：新店铺预测

### 1. 预测新店铺销量
```bash
POST /api/v1/newstore/predict
Content-Type: application/json

{
  "latitude": 35.6762,
  "longitude": 139.6503,
  "characteristics": {
    "population": 50000,
    "storeLocation": "商业",
    "storeType": "1",
    "complexFacilities": "有",
    "parkingAvailable": "有",
    "storefrontArea": 120.5,
    "rent": 500000
  },
  "poiCounts": {
    "office": 150,
    "industrialLogistics": 20,
    "educationCulture": 30,
    "tourism": 10,
    "retailDining": 200
  }
}
```

### 2. 健康检查
```bash
GET /api/v1/newstore/health
```

---

## 💡 前端集成示例

### React/Vue 示例

```javascript
// 1. 获取店铺列表
const stores = await fetch('http://localhost:8000/api/v1/monthly/stores')
  .then(res => res.json());

// 2. 异步生成预测报告
async function generateReport(storeId) {
  // 触发生成
  await fetch(`http://localhost:8000/api/v1/monthly/prediction/${storeId}/generate`, {
    method: 'POST'
  });
  
  // 轮询状态
  while (true) {
    await new Promise(r => setTimeout(r, 10000)); // 等待10秒
    
    const status = await fetch(
      `http://localhost:8000/api/v1/monthly/prediction/${storeId}/status`
    ).then(res => res.json());
    
    if (status.status === 'exists') {
      // 获取报告
      return await fetch(
        `http://localhost:8000/api/v1/monthly/prediction/${storeId}`
      ).then(res => res.json());
    }
  }
}

// 3. 新店铺预测
async function predictNewStore(data) {
  const result = await fetch('http://localhost:8000/api/v1/newstore/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  }).then(res => res.json());
  
  console.log('推荐预测销量:', result.top2_avg);
  return result;
}
```

---

## 📊 关键字段说明

### 预测报告指标
| 字段 | 说明 | 优秀值 |
|------|------|--------|
| qwk | 二次加权Kappa | > 0.8 |
| accuracy | 准确率 | > 0.7 |
| mae | 平均绝对误差 | < 0.5 |

### 店舗立地类型
- 住宅
- 商业
- 郊外
- 车站前

### 店舗タイプ
- 1: 建筑内
- 2: 路边

---

## ⚠️ 注意事项

1. **任务1预测时间**: 5-15分钟，建议使用异步接口
2. **任务2预测时间**: 30-60秒，需显示加载状态
3. **推荐预测值**: 使用 `top2_avg`（平衡准确性和稳定性）
4. **并发限制**: 避免同时请求过多预测
5. **错误处理**: 检查 HTTP 状态码和 `detail` 字段

---

## 🔧 环境变量配置

```bash
# LLM API（任务1和任务2共用）
OPENAI_API_KEY=your_openai_api_key
OPENAI_BASE_URL=https://api.gptsapi.net/v1

# 任务1（可选，不设置则使用 OPENAI_API_KEY）
LLM_API_KEY=your_openai_api_key
LLM_BASE_URL=https://api.gptsapi.net/v1
LLM_MODEL=deepseek-chat

# 任务2专用
MAPBOX_TOKEN=your_mapbox_token
```

---

## 📖 完整文档

详细文档请查看: [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)
