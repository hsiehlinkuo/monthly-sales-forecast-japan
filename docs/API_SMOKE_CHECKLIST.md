# API Smoke Checklist

Use this checklist to quickly confirm that the core Task 1 and Task 2 endpoints are working.

## 1. Start the service

```bash
./start_api.sh
```

The default bind address is `http://127.0.0.1:8000`.

## 2. Lightweight required checks

Recommended after every meaningful change:

```bash
python scripts/smoke_api_checks.py
```

Default checks:
- `GET /health`
- `GET /api/v1/monthly/stores`
- `GET /api/v1/monthly/stores/{store_id}`
- `GET /api/v1/monthly/prediction/{store_id}/status`

Optional governance and observability checks:
- `GET /api/v1/monthly/runs/overview?scan_limit=50`
- `GET /api/v1/monthly/runs/dashboard?scan_limit=50&recent_limit=10`
- `GET /api/v1/monthly/runs?limit=5&offset=0`

## 3. Optional heavyweight checks

Recommended before a release:

```bash
python scripts/smoke_api_checks.py --run-task2-predict --run-task1-predict-now
```

Notes:
- These calls trigger real predictions and depend on external models, APIs, and network access.
- They can take noticeably longer to complete.

## 4. Common Parameters

```bash
python scripts/smoke_api_checks.py \
  --base-url http://127.0.0.1:8000 \
  --store-id 330155 \
  --timeout 20
```

## 5. Interpreting Results

- All checks passed: exit code `0`
- Any check failed: exit code `1`
- If the service is not running, you will usually see `Connection refused`; start the API and retry
