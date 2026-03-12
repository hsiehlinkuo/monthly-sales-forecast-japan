# 前端集成指南

本文档提供完整的前端集成示例和最佳实践。

---

## 📋 目录

- [环境配置](#环境配置)
- [TypeScript 类型定义](#typescript-类型定义)
- [React 集成示例](#react-集成示例)
- [Vue 3 集成示例](#vue-3-集成示例)
- [错误处理](#错误处理)
- [性能优化](#性能优化)

---

## 环境配置

### 前端环境变量

```bash
# React (.env)
REACT_APP_API_URL=http://localhost:8000

# Vue (.env)
VITE_API_URL=http://localhost:8000

# Next.js (.env.local)
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## TypeScript 类型定义

```typescript
// types/api.ts

// ==================== 通用类型 ====================
export interface ApiResponse<T> {
  data?: T;
  error?: string;
}

// ==================== 任务1类型 ====================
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

export interface PredictResult {
  month: string;
  next_month: string;
  predicted_level: number;
  reasoning: string[];
  actual_level?: number;
}

export interface PredictionReport {
  shop_id: string;
  shop_name: string;
  train_metrics: Metrics;
  predict_initial_metrics: Metrics;
  predict_reflection_metrics: Metrics;
  train_results: TrainResult[];
  predict_results_initial: PredictResult[];
  predict_results_with_reflection: PredictResult[];
}

export interface PredictionStatus {
  store_id: string;
  status: 'exists' | 'generating' | 'not_found';
  message: string;
  elapsed_seconds?: number;
}

// ==================== 任务2类型 ====================
export interface StoreCharacteristics {
  population: number;
  storeLocation: '住宅' | '商业' | '郊外' | '车站前';
  storeType: '1' | '2';
  complexFacilities: '有' | '无';
  parkingAvailable: '有' | '无';
  storefrontArea: number;
  rent: number;
}

export interface POICounts {
  office: number;
  industrialLogistics: number;
  educationCulture: number;
  tourism: number;
  retailDining: number;
}

export interface NewStoreRequest {
  latitude: number;
  longitude: number;
  characteristics: StoreCharacteristics;
  poiCounts?: POICounts;
}

export interface SimilarStore {
  store_id: string;
  store_name: string;
  similarity_score: number;
  avg_sales: number;
  predicted_sales: number;
  satellite_image_path: string;
}

export interface PredictionResult {
  new_store_id: string;
  top1_prediction: number;
  top2_avg: number;
  top3_avg: number;
  top4_avg: number;
  top5_avg: number;
  similar_stores: SimilarStore[];
  reasoning: string;
}
```

---

## React 集成示例

### 1. API 客户端封装

```typescript
// src/services/apiClient.ts
import axios, { AxiosInstance, AxiosError } from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 120000, // 2分钟
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // 响应拦截器
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        if (error.response) {
          const detail = (error.response.data as any)?.detail || '请求失败';
          throw new Error(detail);
        } else if (error.request) {
          throw new Error('网络错误，请检查连接');
        } else {
          throw error;
        }
      }
    );
  }

  // 任务1 API
  async getStores() {
    const response = await this.client.get('/api/v1/monthly/stores');
    return response.data;
  }

  async searchStores(keyword: string) {
    const response = await this.client.get('/api/v1/monthly/stores/search', {
      params: { q: keyword },
    });
    return response.data;
  }

  async getPredictionReport(storeId: string) {
    const response = await this.client.get(`/api/v1/monthly/prediction/${storeId}`);
    return response.data;
  }

  async generatePrediction(storeId: string) {
    const response = await this.client.post(
      `/api/v1/monthly/prediction/${storeId}/generate`
    );
    return response.data;
  }

  async checkPredictionStatus(storeId: string) {
    const response = await this.client.get(
      `/api/v1/monthly/prediction/${storeId}/status`
    );
    return response.data;
  }

  // 任务2 API
  async predictNewStore(request: NewStoreRequest) {
    const response = await this.client.post('/api/v1/newstore/predict', request);
    return response.data;
  }

  async checkNewStoreHealth() {
    const response = await this.client.get('/api/v1/newstore/health');
    return response.data;
  }
}

export default new ApiClient();
```

### 2. 自定义 Hook

```typescript
// src/hooks/usePrediction.ts
import { useState, useCallback } from 'react';
import apiClient from '../services/apiClient';
import type { PredictionReport, PredictionStatus } from '../types/api';

export const usePrediction = () => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const generateAndWait = useCallback(
    async (
      storeId: string,
      onProgress?: (status: PredictionStatus) => void
    ): Promise<PredictionReport> => {
      setLoading(true);
      setError(null);

      try {
        // 触发生成
        const generateResult = await apiClient.generatePrediction(storeId);

        if (generateResult.status === 'exists') {
          return await apiClient.getPredictionReport(storeId);
        }

        // 轮询状态
        while (true) {
          await new Promise((resolve) => setTimeout(resolve, 10000));

          const status = await apiClient.checkPredictionStatus(storeId);
          onProgress?.(status);

          if (status.status === 'exists') {
            return await apiClient.getPredictionReport(storeId);
          } else if (status.status === 'not_found') {
            throw new Error('预测报告生成失败');
          }
        }
      } catch (err: any) {
        setError(err.message);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { loading, error, generateAndWait };
};
```

### 3. 组件示例

```typescript
// src/components/PredictionDashboard.tsx
import React, { useState } from 'react';
import { usePrediction } from '../hooks/usePrediction';
import type { PredictionReport } from '../types/api';

const PredictionDashboard: React.FC = () => {
  const { loading, error, generateAndWait } = usePrediction();
  const [storeId, setStoreId] = useState('330155');
  const [report, setReport] = useState<PredictionReport | null>(null);
  const [progress, setProgress] = useState('');

  const handleGenerate = async () => {
    try {
      const result = await generateAndWait(storeId, (status) => {
        if (status.status === 'generating') {
          setProgress(`生成中... 已用时 ${status.elapsed_seconds} 秒`);
        }
      });
      setReport(result);
      setProgress('完成');
    } catch (err) {
      console.error('生成失败:', err);
    }
  };

  return (
    <div className="prediction-dashboard">
      <h1>月度销量预测</h1>

      <div className="input-group">
        <input
          type="text"
          value={storeId}
          onChange={(e) => setStoreId(e.target.value)}
          placeholder="输入店铺ID"
        />
        <button onClick={handleGenerate} disabled={loading}>
          {loading ? '生成中...' : '生成预测报告'}
        </button>
      </div>

      {loading && <div className="progress">{progress}</div>}
      {error && <div className="error">错误: {error}</div>}

      {report && (
        <div className="report">
          <h2>{report.shop_name}</h2>
          <div className="metrics">
            <h3>预测指标</h3>
            <p>QWK: {report.predict_reflection_metrics.qwk.toFixed(4)}</p>
            <p>准确率: {(report.predict_reflection_metrics.accuracy * 100).toFixed(2)}%</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default PredictionDashboard;
```

---

## Vue 3 集成示例

### 1. API 服务

```typescript
// src/services/api.ts
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

export const api = {
  // 任务1
  getStores: () => apiClient.get('/api/v1/monthly/stores'),
  getPrediction: (storeId: string) =>
    apiClient.get(`/api/v1/monthly/prediction/${storeId}`),
  generatePrediction: (storeId: string) =>
    apiClient.post(`/api/v1/monthly/prediction/${storeId}/generate`),
  checkStatus: (storeId: string) =>
    apiClient.get(`/api/v1/monthly/prediction/${storeId}/status`),

  // 任务2
  predictNewStore: (data: any) => apiClient.post('/api/v1/newstore/predict', data),
};
```

### 2. Composable

```typescript
// src/composables/usePrediction.ts
import { ref } from 'vue';
import { api } from '../services/api';

export function usePrediction() {
  const loading = ref(false);
  const error = ref<string | null>(null);
  const report = ref(null);

  const generateAndWait = async (storeId: string) => {
    loading.value = true;
    error.value = null;

    try {
      const { data: generateResult } = await api.generatePrediction(storeId);

      if (generateResult.status === 'exists') {
        const { data } = await api.getPrediction(storeId);
        report.value = data;
        return;
      }

      // 轮询
      while (true) {
        await new Promise((resolve) => setTimeout(resolve, 10000));

        const { data: status } = await api.checkStatus(storeId);

        if (status.status === 'exists') {
          const { data } = await api.getPrediction(storeId);
          report.value = data;
          break;
        }
      }
    } catch (err: any) {
      error.value = err.message;
    } finally {
      loading.value = false;
    }
  };

  return {
    loading,
    error,
    report,
    generateAndWait,
  };
}
```

### 3. 组件示例

```vue
<!-- src/components/PredictionView.vue -->
<template>
  <div class="prediction-view">
    <h1>月度销量预测</h1>

    <div class="input-group">
      <input v-model="storeId" placeholder="输入店铺ID" />
      <button @click="handleGenerate" :disabled="loading">
        {{ loading ? '生成中...' : '生成预测报告' }}
      </button>
    </div>

    <div v-if="loading" class="loading">生成中...</div>
    <div v-if="error" class="error">错误: {{ error }}</div>

    <div v-if="report" class="report">
      <h2>{{ report.shop_name }}</h2>
      <div class="metrics">
        <p>QWK: {{ report.predict_reflection_metrics.qwk.toFixed(4) }}</p>
        <p>准确率: {{ (report.predict_reflection_metrics.accuracy * 100).toFixed(2) }}%</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { usePrediction } from '../composables/usePrediction';

const storeId = ref('330155');
const { loading, error, report, generateAndWait } = usePrediction();

const handleGenerate = () => {
  generateAndWait(storeId.value);
};
</script>
```

---

## 错误处理

### 统一错误处理

```typescript
// src/utils/errorHandler.ts
export class ApiError extends Error {
  constructor(
    message: string,
    public statusCode?: number,
    public detail?: any
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

export function handleApiError(error: any): string {
  if (error.response) {
    const status = error.response.status;
    const detail = error.response.data?.detail;

    switch (status) {
      case 400:
        return `请求参数错误: ${detail}`;
      case 404:
        return `资源不存在: ${detail}`;
      case 500:
        return `服务器错误: ${detail}`;
      case 503:
        return `服务不可用: ${detail}`;
      default:
        return detail || '请求失败';
    }
  } else if (error.request) {
    return '网络错误，请检查连接';
  } else {
    return error.message || '未知错误';
  }
}
```

---

## 性能优化

### 1. 请求缓存

```typescript
// src/utils/cache.ts
class RequestCache {
  private cache = new Map<string, { data: any; timestamp: number }>();
  private ttl = 5 * 60 * 1000; // 5分钟

  get(key: string) {
    const item = this.cache.get(key);
    if (!item) return null;

    if (Date.now() - item.timestamp > this.ttl) {
      this.cache.delete(key);
      return null;
    }

    return item.data;
  }

  set(key: string, data: any) {
    this.cache.set(key, { data, timestamp: Date.now() });
  }

  clear() {
    this.cache.clear();
  }
}

export const requestCache = new RequestCache();
```

### 2. 防抖和节流

```typescript
// src/utils/debounce.ts
export function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: NodeJS.Timeout;

  return function executedFunction(...args: Parameters<T>) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };

    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
}
```

---

## 完整示例项目结构

```
src/
├── components/
│   ├── StoreList.tsx
│   ├── PredictionReport.tsx
│   └── NewStorePrediction.tsx
├── hooks/
│   ├── usePrediction.ts
│   └── useNewStore.ts
├── services/
│   └── apiClient.ts
├── types/
│   └── api.ts
├── utils/
│   ├── errorHandler.ts
│   ├── cache.ts
│   └── debounce.ts
└── App.tsx
```

---

**文档版本**: 1.0.0  
**最后更新**: 2026-03-12
