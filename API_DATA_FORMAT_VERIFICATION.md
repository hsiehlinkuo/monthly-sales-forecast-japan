# API Data Format Verification Report

## Frontend/Backend Format Comparison

### 1. Store list endpoint

**Endpoint**: `GET /api/v1/monthly/stores`

**Frontend expectation**

```typescript
Array<{
  storeId: string
  storeName: string
  latitude: number
  longitude: number
  address?: string
  prefecture?: string
  city?: string
}>
```

**Backend response**

```python
Array<{
  storeId: str
  storeName: str
  latitude: float
  longitude: float
  address: Optional[str]
  prefecture: Optional[str]
  city: Optional[str]
}>
```

**Status**: fully aligned

### 2. Forecast report endpoint

**Endpoint**: `GET /api/v1/monthly/prediction/{storeId}`

**Frontend expectation**

```typescript
{
  storeId: string
  storeName: string
  errorMetrics: {
    mae: number
    mape: number
    wmape: number
  }
  monthlyData: Array<{
    month: string
    predictionSales: number
    actualSales?: number
    reasoning?: string[]
  }>
  generatedAt: Date
  status?: "ready" | "generating"
  message?: string
  isPlaceholder?: boolean
  hasReflections?: boolean
  estimatedTime?: string
}
```

**Backend response after fixes**

```python
{
  storeId: str
  storeName: str
  errorMetrics: {
    mae: float
    mape: float
    wmape: float
  }
  monthlyData: Array<{
    month: str
    predictionSales: float
    actualSales: Optional[float]
    reasoning: List[str]
  }>
  generatedAt: str
  status: Optional[str]
  message: Optional[str]
  isPlaceholder: Optional[bool]
  hasReflections: Optional[bool]
  estimatedTime: Optional[str]
}
```

**Fixes applied**
- `shop_id` -> `storeId`
- `shop_name` -> `storeName`
- complex training metrics -> simplified `errorMetrics`
- multiple result arrays -> unified `monthlyData`

**Status**: aligned after fixes

### 3. New-store prediction endpoint

**Endpoint**: `POST /api/v1/newstore/predict`

**Frontend request**

```typescript
{
  latitude: number
  longitude: number
  characteristics: {
    population: number
    storeLocation: string
    storeType: string
    complexFacilities: string
    parkingAvailable: string
    storefrontArea: number
    rent: number
  }
  poiCounts: {
    office: number
    industrialLogistics: number
    educationCulture: number
    tourism: number
    retailDining: number
  }
}
```

**Frontend expected response**

```typescript
{
  similar_stores: Array<{
    store_id: string
    store_name: string
    latitude: number
    longitude: number
    avg_sales: number
    predicted_sales: number | null
  }>
  top1_prediction: number
  top2_avg: number
  top3_avg: number
  top4_avg: number
  top5_avg: number
}
```

**Backend response after fixes**

```python
{
  similar_stores: Array<{
    store_id: str
    store_name: str
    latitude: float
    longitude: float
    avg_sales: float
    predicted_sales: Optional[float]
  }>
  top1_prediction: float
  top2_avg: float
  top3_avg: float
  top4_avg: float
  top5_avg: float
}
```

**Fixes applied**
- request payload already matched the frontend shape
- added missing `latitude` and `longitude`
- added `avg_sales` and `predicted_sales` needed by the report page
- added `top3_avg`, `top4_avg`, and `top5_avg`

**Status**: aligned after fixes

## Implementation Details

### 1. Report transformation

The backend added `transform_report_to_frontend_format()` to normalize report payloads:

```python
def transform_report_to_frontend_format(raw_data: dict) -> dict:
    return {
        "storeId": raw_data.get("shop_id", ""),
        "storeName": raw_data.get("shop_name", ""),
        "errorMetrics": {
            "mae": reflection_metrics.get("mae", 0.0),
            "mape": reflection_metrics.get("mape", 0.0),
            "wmape": reflection_metrics.get("wmape", 0.0),
        },
        "monthlyData": monthly_data,
        "generatedAt": datetime.now().isoformat(),
    }
```

### 2. New-store response models

The backend updated `SimilarStoreAPI` and `NewStorePredictionAPIResponse` so the API surface matches frontend expectations.

### 3. Mock and fixture data

Fixture generation was updated to include realistic latitude and longitude values for sample stores.

## How to Verify

### 1. Run the API test script

```bash
python test_api.py
```

This validates:
- field names
- data types
- required fields

### 2. Use the debug page

Open `前端/pkuscl-llm/debug_api.html` in the browser and test the endpoints directly.

### 3. Run frontend integration checks

Start the frontend and confirm:
- the store list loads
- forecast reports load correctly
- the new-store prediction flow works

## Compatibility Summary

| Endpoint | Request format | Response format | Field match | Type match | Status |
|---|---|---|---|---|---|
| Store list | N/A | Yes | Yes | Yes | Fully compatible |
| Forecast report | Yes | Yes | Yes | Yes | Fully compatible |
| New-store prediction | Yes | Yes | Yes | Yes | Fully compatible |

## Frontend Impact

No frontend code changes are required:

- API paths stay the same
- request payloads stay the same
- response payloads match the frontend types
- auth-header handling remains compatible
- error handling remains compatible

## Deployment Recommendation

1. Start the backend:

```bash
bash start_api_frontend_compatible.sh
```

2. Verify API formats:

```bash
python test_api.py
```

3. Start the frontend:

```bash
cd 前端/pkuscl-llm
npm run dev
```

4. Validate end-to-end integration by checking store loading, report rendering, and new-store prediction.
