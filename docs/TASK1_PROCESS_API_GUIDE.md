# Task1 `/process` API Guide

This document explains the aggregated Task1 historical-store forecasting endpoint:

- `GET /api/v1/monthly/prediction/{store_id}/process`

This endpoint is intended for direct frontend consumption because it returns:
- report lifecycle status
- forecast report payload
- latest run summary
- stage progress
- structured events
- a recommended polling interval

## 1. Overview

### Endpoint

```http
GET /api/v1/monthly/prediction/{store_id}/process
```

### Typical use cases

This endpoint is a good fit for the Task1 historical-store forecast page, especially when:
- a user selects a store on the map and clicks Predict
- the page should auto-start generation if needed
- the page needs polling while generation is running
- the page should show final results as soon as they are ready
- the page should expose backend stage status and events

### Design goal

This is a single aggregated query endpoint. It exists so the frontend does not need to coordinate multiple APIs for:
- whether a report exists
- whether generation is running
- what the result is
- how far the latest run has progressed
- which events the latest run emitted
- how long the frontend should wait before polling again

## 2. Parameters

### Path parameter

#### `store_id`

Store ID, for example:

```text
330155
```

### Query parameters

#### `auto_start`

Whether to automatically start background generation if the report does not exist.

- type: `boolean`
- default: `true`

Behavior:
- `true`: generate automatically when no report exists yet
- `false`: query only and never trigger generation

#### `input_code`

Prediction scheme code selected by the frontend.

- type: `string`
- allowed values: `11`, `12`, `22`, `32`, `42`, `52`

Behavior:
- controls which data combination and prompt template are used
- caches results separately per `input_code`
- the frontend should keep the same `input_code` for one complete forecasting flow

Mapping:

| Frontend label | `input_code` |
|---|---|
| Sales + trend | `11` |
| Sales + trend (detailed analysis) | `12` |
| Sales + trend + map | `22` |
| All data (highest accuracy) | `32` |
| Sales + trend + map + traffic | `42` |
| Sales + trend + map + promotion | `52` |

#### `events_limit`

- type: `integer`
- default: `200`
- min: `1`
- max: `2000`

#### `events_offset`

- type: `integer`
- default: `0`
- min: `0`

## 3. Example Requests

### Recommended default usage

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=true&input_code=32
```

### Query only, no auto-start

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=false&input_code=32
```

### With event pagination

```http
GET /api/v1/monthly/prediction/330155/process?auto_start=true&input_code=32&events_limit=100&events_offset=0
```

## 4. Response Shape

Schema reference:
- [task1.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/api/schemas/task1.py#L360)

Typical response:

```json
{
  "store_id": "330155",
  "lifecycle": {
    "store_id": "330155",
    "status": "generating",
    "message": "Forecast report is being generated",
    "elapsed_seconds": 12,
    "has_reflections": true,
    "estimated_time": "5-10 minutes"
  },
  "report": {
    "storeId": "330155",
    "storeName": "山陽下市店",
    "errorMetrics": {
      "mae": 0.0,
      "mape": 0.0,
      "wmape": 0.0
    },
    "monthlyData": [],
    "generatedAt": "2026-03-31T15:00:00",
    "status": "generating",
    "message": "Forecast report does not exist yet; background generation has started",
    "isPlaceholder": true,
    "hasReflections": true,
    "estimatedTime": "5-10 minutes"
  },
  "latest_run": {
    "run_id": "task1_20260331_xxx",
    "status": "running",
    "created_at": "2026-03-31T15:00:00",
    "updated_at": "2026-03-31T15:00:12",
    "mode": "parallel"
  },
  "progress": {
    "run_id": "task1_20260331_xxx",
    "updated_at": "2026-03-31T15:00:12",
    "stages": {
      "data_check": {
        "status": "completed",
        "duration_sec": 0.31,
        "metrics": {},
        "error": null,
        "updated_at": "2026-03-31T15:00:01"
      }
    }
  },
  "events": {
    "run_id": "task1_20260331_xxx",
    "total": 12,
    "limit": 200,
    "offset": 0,
    "events": []
  },
  "checkpoints": {
    "run_id": "task1_20260331_xxx",
    "count": 2,
    "checkpoints": []
  },
  "poll_after_seconds": 3
}
```

## 5. Field Reference

### `store_id`

The current target store ID.

### `lifecycle`

Report lifecycle state. It tells the frontend:
- whether a report exists
- whether generation is still running
- how long the current generation has been running

Key fields:
- `status`: `not_found`, `generating`, `exists`
- `message`
- `elapsed_seconds`
- `has_reflections`
- `estimated_time`

### `report`

The report payload itself.

Behavior:
- if the report is ready, this is the final display payload
- if generation is still running, this can be a placeholder object

Frontend-critical fields:
- `report.storeName`
- `report.errorMetrics`
- `report.monthlyData`

### `latest_run`

Summary of the most recent backend run.

Fields:
- `run_id`
- `status`
- `created_at`
- `updated_at`
- `mode`

Useful for:
- showing the latest run status in the UI
- confirming whether a real backend task is actually running

### `progress`

Stage-level progress for the latest run.

Common stage names:
- `data_check`
- `data_prepare`
- `train_preload`
- `train_predict`
- `train_reflect`
- `predict_preload`
- `predict_initial`
- `predict_reflection`
- `evaluate`

Per-stage fields usually include:
- `status`
- `duration_sec`
- `metrics`
- `error`
- `updated_at`

This is useful for progress bars, step views, and diagnostics panels.

### `events`

Structured event list for the latest run. Useful for:
- debugging pages
- execution trace views
- failure investigation

### `checkpoints`

Saved checkpoints for the latest run. Mostly useful for:
- development
- operational diagnostics

Most business-facing pages do not need to render them.

### `poll_after_seconds`

Backend-recommended polling interval:
- `3` while generating
- `30` otherwise

The frontend should prefer this value instead of hardcoding its own poll cadence.

## 6. Actual Functional Behavior

This endpoint is not just a report reader. It combines several behaviors:

### Auto-start generation

When `auto_start=true` and no report exists:
- the backend starts background generation automatically
- the endpoint immediately returns a generating placeholder

The frontend does not need to call `/generate` and `/status` separately first.

### Lifecycle query

The endpoint always returns `lifecycle`, which tells the frontend:
- whether a result exists
- whether generation is running
- how long it has been running

### Final report delivery

If the report exists, `report` already contains the final display payload.

### Run progress

If there is a recent run, the response also includes:
- `latest_run`
- `progress`
- `events`
- `checkpoints`

That makes the endpoint suitable for both production UI polling and debug tooling.

### Per-`input_code` result isolation

Results are cached separately for:
- `11`
- `12`
- `22`
- `32`
- `42`
- `52`

Different forecasting schemes for the same store will not overwrite each other.

## 7. Internal Flow

Implementation entrypoint:
- [task1_api_service.py](/Users/xiepingguo/Desktop/202603/月度销量预测材料_副本3/api/service_layer/task1_api_service.py#L434)

High-level flow:
1. validate `input_code`, `events_limit`, and `events_offset`
2. fetch the report or auto-start generation if requested
3. derive lifecycle state
4. locate the latest run for the store
5. fetch progress, events, and checkpoints if a run exists
6. compute the recommended polling interval

## 8. Error Cases

### Invalid `input_code`

Returns:

```http
400 Bad Request
```

### Invalid pagination

Also returns `400` if:
- `events_limit < 1`
- `events_offset < 0`

## 9. Related Endpoints

Even though `/process` is enough for the main frontend flow, these supporting APIs still exist:

### Status only

```http
GET /api/v1/monthly/prediction/{store_id}/status?input_code=32
```

### Trigger generation only

```http
POST /api/v1/monthly/prediction/{store_id}/generate?input_code=32
```

### Synchronous prediction

```http
POST /api/v1/monthly/prediction/{store_id}/predict-now?skip_train=true&input_code=32
```

### Report only

```http
GET /api/v1/monthly/prediction/{store_id}?input_code=32
```

## 10. Recommended Frontend Usage

For the historical-store forecast page, use `/process` as the primary API:

```http
GET /api/v1/monthly/prediction/{store_id}/process?auto_start=true&input_code={11|12|22|32|42|52}
```

Why:
- one endpoint handles start, status, result, and progress
- it is ideal for polling
- it directly supports the six forecasting schemes
