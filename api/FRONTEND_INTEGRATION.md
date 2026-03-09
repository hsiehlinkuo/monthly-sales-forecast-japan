# 前端对接文档

## API基础信息

- **Base URL**: `http://localhost:8000` (开发环境)
- **生产环境**: 待定
- **API文档**: `http://localhost:8000/docs`
- **Content-Type**: `application/json`

## 快速开始

### 1. 检查API状态

```javascript
// 健康检查
fetch('http://localhost:8000/health')
  .then(res => res.json())
  .then(data => console.log(data));
```

### 2. 获取所有店铺

```javascript
// GET /api/stores
fetch('http://localhost:8000/api/stores')
  .then(res => res.json())
  .then(stores => {
    console.log('店铺列表:', stores);
    // stores 是一个数组，每个元素包含：
    // { storeId, storeName, latitude, longitude, address, prefecture, city }
  });
```

### 3. 搜索店铺

```javascript
// GET /api/stores/search?q=蒲田
const keyword = '蒲田';
fetch(`http://localhost:8000/api/stores/search?q=${encodeURIComponent(keyword)}`)
  .then(res => res.json())
  .then(stores => console.log('搜索结果:', stores));
```

### 4. 获取店铺详情

```javascript
// GET /api/stores/{storeId}
const storeId = '330155';
fetch(`http://localhost:8000/api/stores/${storeId}`)
  .then(res => res.json())
  .then(store => console.log('店铺详情:', store));
```

### 5. 获取预测报告（支持自动生成）

```javascript
// GET /api/prediction/{storeId}
const storeId = '330155';
fetch(`http://localhost:8000/api/prediction/${storeId}`)
  .then(res => {
    if (res.status === 202) {
      // 正在生成中
      console.log('预测报告正在生成中，请稍后再试');
      return null;
    }
    if (!res.ok) throw new Error('获取失败');
    return res.json();
  })
  .then(report => {
    if (report) {
      console.log('预测报告:', report);
      // report 包含：
      // - shop_id, shop_name
      // - train_metrics (训练指标)
      // - predict_initial_metrics (初始预测指标)
      // - predict_reflection_metrics (反思预测指标)
      // - train_results (训练结果数组)
      // - predict_results_initial (初始预测结果)
      // - predict_results_with_reflection (反思预测结果)
      // - predict_results_with_sales (销量预测结果)
    }
  });
```

### 5.1 触发异步生成（推荐）

```javascript
// POST /api/prediction/{storeId}/generate
const storeId = '330155';
fetch(`http://localhost:8000/api/prediction/${storeId}/generate`, {
  method: 'POST'
})
  .then(res => res.json())
  .then(data => {
    console.log('生成任务已启动:', data);
    // data 包含：
    // - message: 提示信息
    // - store_id: 店铺ID
    // - status: "generating"
    // - has_reflections: 是否有历史数据
    // - estimated_time: 预计时间
  });
```

### 5.2 检查生成状态

```javascript
// GET /api/prediction/{storeId}/status
const storeId = '330155';
fetch(`http://localhost:8000/api/prediction/${storeId}/status`)
  .then(res => res.json())
  .then(status => {
    console.log('状态:', status);
    // status.status 可能的值：
    // - "exists": 报告已存在
    // - "generating": 正在生成中
    // - "not_found": 报告不存在
  });
```

### 6. 批量获取预测报告

```javascript
// POST /api/prediction/batch
fetch('http://localhost:8000/api/prediction/batch', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    storeIds: ['330155', '271122']
  })
})
  .then(res => res.json())
  .then(reports => console.log('批量预测报告:', reports));
```

### 7. 创建新店铺位置

```javascript
// POST /api/new-stores
fetch('http://localhost:8000/api/new-stores', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    latitude: 35.6762,
    longitude: 139.6503,
    characteristics: {
      population: 50000,
      storeLocation: "商业",
      storeType: "1",
      complexFacilities: "有",
      parkingAvailable: "有",
      storefrontArea: 150,
      rent: 500000
    },
    poiCounts: {
      office: 25,
      industrialLogistics: 8,
      educationCulture: 12,
      tourism: 5,
      retailDining: 45
    }
  })
})
  .then(res => res.json())
  .then(data => {
    console.log('新店铺位置ID:', data.positionId);
    console.log('相似店铺:', data.similarStores);
  });
```

### 8. 生成新店铺预测

```javascript
// POST /api/new-stores/{positionId}/predict
const positionId = 'pos_20240115_001';
fetch(`http://localhost:8000/api/new-stores/${positionId}/predict`, {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    characteristics: {
      population: 50000,
      storeLocation: "商业",
      storeType: "1",
      complexFacilities: "有",
      parkingAvailable: "有",
      storefrontArea: 150,
      rent: 500000
    },
    poiCounts: {
      office: 25,
      industrialLogistics: 8,
      educationCulture: 12,
      tourism: 5,
      retailDining: 45
    }
  })
})
  .then(res => res.json())
  .then(prediction => {
    console.log('预测销量:', prediction.predictedSales);
    console.log('置信度:', prediction.confidence);
    console.log('最终预测:', prediction.finalPredictionSales);
  });
```

## React/Vue 示例

### React Hooks 示例

```jsx
import { useState, useEffect } from 'react';

const API_BASE_URL = 'http://localhost:8000';

// 获取所有店铺
function StoreList() {
  const [stores, setStores] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE_URL}/api/stores`)
      .then(res => {
        if (!res.ok) throw new Error('获取店铺列表失败');
        return res.json();
      })
      .then(data => {
        setStores(data);
        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  if (loading) return <div>加载中...</div>;
  if (error) return <div>错误: {error}</div>;

  return (
    <ul>
      {stores.map(store => (
        <li key={store.storeId}>
          {store.storeName} - {store.storeId}
        </li>
      ))}
    </ul>
  );
}

// 获取预测报告
function PredictionReport({ storeId }) {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE_URL}/api/prediction/${storeId}`)
      .then(res => res.json())
      .then(data => {
        setReport(data);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, [storeId]);

  if (loading) return <div>加载中...</div>;
  if (!report) return <div>未找到预测报告</div>;

  return (
    <div>
      <h2>{report.shop_name} ({report.shop_id})</h2>
      <h3>训练指标</h3>
      <ul>
        <li>样本数: {report.train_metrics.count}</li>
        <li>QWK: {report.train_metrics.qwk.toFixed(4)}</li>
        <li>准确率: {(report.train_metrics.accuracy * 100).toFixed(2)}%</li>
      </ul>
    </div>
  );
}
```

### Vue 3 Composition API 示例

```vue
<template>
  <div>
    <h2>店铺列表</h2>
    <div v-if="loading">加载中...</div>
    <div v-else-if="error">错误: {{ error }}</div>
    <ul v-else>
      <li v-for="store in stores" :key="store.storeId">
        {{ store.storeName }} - {{ store.storeId }}
      </li>
    </ul>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';

const API_BASE_URL = 'http://localhost:8000';
const stores = ref([]);
const loading = ref(true);
const error = ref(null);

onMounted(async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/api/stores`);
    if (!response.ok) throw new Error('获取店铺列表失败');
    stores.value = await response.json();
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
});
</script>
```

### Axios 示例

```javascript
import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  }
});

// 获取所有店铺
export const getAllStores = () => api.get('/api/stores');

// 搜索店铺
export const searchStores = (keyword) => 
  api.get('/api/stores/search', { params: { q: keyword } });

// 获取店铺详情
export const getStoreById = (storeId) => 
  api.get(`/api/stores/${storeId}`);

// 获取预测报告
export const getPredictionReport = (storeId) => 
  api.get(`/api/prediction/${storeId}`);

// 批量获取预测报告
export const getBatchPredictions = (storeIds) => 
  api.post('/api/prediction/batch', { storeIds });

// 创建新店铺
export const createNewStore = (data) => 
  api.post('/api/new-stores', data);

// 预测新店铺
export const predictNewStore = (positionId, data) => 
  api.post(`/api/new-stores/${positionId}/predict`, data);

// 使用示例
async function example() {
  try {
    const { data: stores } = await getAllStores();
    console.log('店铺列表:', stores);
    
    const { data: report } = await getPredictionReport('330155');
    console.log('预测报告:', report);
  } catch (error) {
    console.error('API错误:', error.response?.data || error.message);
  }
}
```

## 错误处理

API使用标准HTTP状态码：

```javascript
fetch('http://localhost:8000/api/stores/999999')
  .then(res => {
    if (!res.ok) {
      // 处理HTTP错误
      if (res.status === 404) {
        throw new Error('店铺不存在');
      } else if (res.status === 400) {
        throw new Error('请求参数错误');
      } else if (res.status === 500) {
        throw new Error('服务器错误');
      }
    }
    return res.json();
  })
  .then(data => console.log(data))
  .catch(error => console.error('错误:', error.message));
```

## TypeScript 类型定义

```typescript
// types.ts
export interface Store {
  storeId: string;
  storeName: string;
  latitude: number;
  longitude: number;
  address?: string;
  prefecture?: string;
  city?: string;
}

export interface Metrics {
  count: number;
  qwk: number;
  accuracy: number;
  mae: number;
  mape: number;
  wmape: number;
}

export interface TrainResult {
  month: string;
  next_month: string;
  predicted_level: number;
  actual_level: number;
  error: number;
  is_correct: boolean;
}

export interface PredictionReport {
  shop_id: string;
  shop_name: string;
  train_metrics: Metrics;
  predict_initial_metrics: Metrics;
  predict_reflection_metrics: Metrics;
  train_results: TrainResult[];
  predict_results_initial: any[];
  predict_results_with_reflection: any[];
  predict_results_with_sales: any[];
}

export interface Characteristics {
  population: number;
  storeLocation: string;
  storeType: string;
  complexFacilities: string;
  parkingAvailable: string;
  storefrontArea: number;
  rent: number;
}

export interface PoiCounts {
  office: number;
  industrialLogistics: number;
  educationCulture: number;
  tourism: number;
  retailDining: number;
}

export interface NewStoreRequest {
  latitude: number;
  longitude: number;
  characteristics: Characteristics;
  poiCounts: PoiCounts;
}

export interface NewStoreResponse {
  positionId: string;
  latitude: number;
  longitude: number;
  characteristics: Characteristics;
  poiCounts: PoiCounts;
  similarStores: Array<{
    storeId: string;
    similarity: number;
  }>;
  createdAt: string;
}
```

## 注意事项

1. **CORS配置**: 确保后端CORS配置包含你的前端域名
2. **错误处理**: 始终处理网络错误和HTTP错误
3. **加载状态**: 显示加载指示器提升用户体验
4. **数据验证**: 在发送请求前验证表单数据
5. **超时处理**: 设置合理的请求超时时间
6. **缓存策略**: 考虑缓存不常变化的数据（如店铺列表）

## 常见问题

### Q: CORS错误怎么办？
A: 确保后端 `.env` 文件中的 `CORS_ORIGINS` 包含你的前端地址。

### Q: 如何处理大量数据？
A: 使用分页或虚拟滚动，避免一次性加载所有数据。

### Q: API响应慢怎么办？
A: 
- 使用加载指示器
- 实现数据缓存
- 考虑使用防抖/节流
- 联系后端优化接口性能

### Q: 如何调试API？
A: 
- 使用浏览器开发者工具的Network标签
- 访问 http://localhost:8000/docs 测试接口
- 使用Postman或类似工具

## 联系方式

如有问题，请联系后端开发团队。
