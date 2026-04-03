# Frontend/Backend Integration Guide

## Overview

This guide explains how the frontend and backend are aligned so the application can run without API contract mismatches.

## Backend Compatibility Changes

### 1. Authentication handling

**Problem**: The frontend sends a JWT token and `clientid`, but the backend did not implement validation logic.

**Solution**: Add an auth middleware that records request metadata and temporarily skips strict validation in development mode.

```python
# api/main.py
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # Read auth headers for diagnostics, but do not validate them in development
    auth_header = request.headers.get("Authorization")
    clientid_header = request.headers.get("clientid")

    # Log request information for debugging
    print(f"Request: {request.method} {request.url}")

    response = await call_next(request)
    return response
```

### 2. Data-model alignment

**Problem**: The frontend uses camelCase while the backend originally expected different naming.

**Solution**: Update backend request/response models to follow frontend naming conventions.

```python
# api/models.py
class NewStoreRequest(BaseModel):
    latitude: float
    longitude: float
    characteristics: Characteristics
    poiCounts: PoiCounts

class NewStorePredictionAPIResponse(BaseModel):
    similar_stores: List[SimilarStoreAPI]
    top1_prediction: float
    top2_avg: float
    # ...
```

### 3. New-store prediction endpoint behavior

**Problem**: The original endpoint depended on a heavier ML path that could fail during initialization.

**Solution**: Keep the unified endpoint and return explicit error codes on failure instead of silently falling back to mock data.

```python
# api/routers/task2_newstore.py
async def predict_new_store(request: NewStoreRequest):
    try:
        return await predict_new_store_api(request, get_service=get_prediction_service)
    except HTTPException:
        raise
```

### 4. Expanded sample store coverage

**Problem**: The project originally exposed only two sample stores.

**Solution**: Expand the sample set to eight stores covering major Tokyo and Osaka areas.

```python
# api/services.py
def load_shop_info() -> dict:
    return {
        "330155": {"storeId": "330155", "storeName": "山陽下市店", ...},
        "271122": {"storeId": "271122", "storeName": "布施駅前店", ...},
        "330090": {"storeId": "330090", "storeName": "新宿店", ...},
        "271100": {"storeId": "271100", "storeName": "梅田店", ...},
        # ...
    }
```

## Startup Guide

### 1. Start the backend

Use the frontend-compatible startup script:

```bash
cd 月度销量预测材料_副本3
bash start_api_frontend_compatible.sh
```

The script will:
- install baseline dependencies if needed
- skip strict checks for optional packages
- start the API on `http://localhost:8000`

### 2. Test the backend API

```bash
cd 月度销量预测材料_副本3
python test_api.py
```

The script validates:
- health endpoint
- store list endpoint
- prediction report endpoint
- new-store prediction endpoint

### 3. Start the frontend

```bash
cd 前端/pkuscl-llm
npm install
npm run dev
```

The frontend is currently configured to talk to `http://1.14.131.78:28040` in `request.ts`.

## API Status

| Endpoint | Path | Status | Notes |
|---|---|---|---|
| Health check | `GET /health` | OK | Basic process health |
| Store list | `GET /api/v1/monthly/stores` | OK | Returns 8 sample stores |
| Prediction report | `GET /api/v1/monthly/prediction/{storeId}` | Partial | Requires the LangGraph service path |
| New-store prediction | `POST /api/v1/newstore/predict` | OK | Uses the real path and returns `503`/`504`/`500` directly on failure |

## Troubleshooting

### 1. Backend fails to start

**Symptoms**: import errors or missing packages

**Fix**:

```bash
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn pydantic pandas python-dotenv
```

### 2. Frontend cannot connect

**Symptoms**: network errors or CORS failures

**Fix**:
1. Confirm the backend is running on `http://localhost:8000`
2. Check the frontend `baseUrl`
3. Inspect browser network errors in DevTools

### 3. New-store prediction returns an error

**Symptoms**: HTTP 500 or service unavailable

**Fix**: The endpoint no longer auto-downgrades. Check `.env`, `TASK2_RF_SOURCE_CSV`, `TASK2_RF_IMAGE_DIR`, and the required external dependencies first.

### 4. Prediction report generation fails

**Symptoms**: 404 or generation timeout

**Fix**:
- Store `330155` has real data already
- Other stores may still need report generation
- Initial generation can take several minutes

## Development Notes

### 1. The frontend does not need code changes

- Keep the frontend unchanged
- The backend now adapts to the frontend's data format and auth conventions

### 2. Authentication

- JWT validation is currently skipped in development mode
- Production should implement real JWT validation

### 3. Data format

- The backend exposes frontend-friendly camelCase payloads where needed
- Response formats match the frontend type definitions

### 4. Error handling

- Service failures now return explicit error codes
- Error messages are more actionable for debugging

## Next Improvements

1. Implement real JWT validation
2. Improve prediction-service dependency management
3. Add more detailed logs and error handling
4. Add database persistence
5. Introduce API rate limiting and caching

## Support

If issues persist:
1. Check backend logs
2. Run `python test_api.py`
3. Inspect the browser network tab in DevTools
