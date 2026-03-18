# Task2 Refactor Guide

## Scope
This guide documents the current refactor baseline for Task2 new-store prediction:

- API request mapping and normalization unified to one source of truth
- LLM orchestration split into reusable components
- FAISS retrieval pipeline split into clear stages
- API input validation tightened at schema boundary
- CLIP embedding path hardened for transformers return-shape compatibility
- Tests expanded to lock behavior

## Single Source of Truth

### Request mapping
- Source: `api/mappers/task2_request_mapper.py`
- Canonical helpers:
  - `normalize_store_location`
  - `normalize_store_type`
  - `to_yes_no`
  - `build_task2_backend_payload`

### Reused by
- API service layer (`api/service_layer/task2_service.py`)
- Task2 converter (`task2_newstore_prediction/utils/converter.py`)
- FAISS normalization (`task2_newstore_prediction/services/faiss_components/normalization.py`)

This removes drift risk from duplicated dictionaries and parsing rules.

## Task2 Pipeline Boundaries

### Prediction service
- File: `task2_newstore_prediction/services/prediction_service.py`
- Stage functions:
  - Satellite download
  - Image embedding
  - Feature extraction
  - Query vector build
  - Similar store search
  - LLM prediction
  - Aggregation + persistence

### LLM service
- File: `task2_newstore_prediction/services/llm_service.py`
- Components:
  - Message content: `services/llm_components/message_content.py`
  - Prompt builder: `services/llm_components/prompt_builder.py`
- Execution structure:
  - Empty-input fast return
  - Sequential path and parallel path split
  - Unified error prediction shape

### FAISS service
- File: `task2_newstore_prediction/services/faiss_service.py`
- Split responsibilities:
  - Search readiness check
  - Candidate-id filtering
  - Query normalization
  - Search-k strategy
  - Similar store collection and trim

## Test Baseline

Current test suite includes:
- request mapper tests
- converter tests
- faiss component/service tests
- llm component/service tests
- prediction service tests
- api service layer and endpoint tests

All tests must pass before merging new changes.

## Change Rules

- Keep behavior stable first, then optimize.
- Add tests whenever modifying mapping/normalization/prompt rules.
- Do not duplicate location/type/Yes-No dictionaries outside mapper layer.
- For new input fields, update mapper first and reuse downstream.

## Reliability Guardrails Added

- Schema-side validation now enforces:
  - `latitude` in `[-90, 90]`
  - `longitude` in `[-180, 180]`
  - `population`, `storefrontArea`, `rent` > 0
  - POI counts >= 0
  - required text fields are non-empty after trim
- CLIP service now supports both:
  - `get_image_features()` returning a Tensor
  - compatibility objects exposing `pooler_output`
- Task2 services no longer mutate `sys.path`; imports rely on package structure.
- Candidate degraded path now reuses a lazily initialized FAISS service instance
  (avoids rebuilding metadata loader on every degraded request).
- `/api/v1/newstore/health` now supports lightweight probe mode:
  - checks env + index/metadata file existence
  - avoids triggering heavy model initialization on first health check
- `/api/v1/newstore/candidate-stores/{store_location}` now prefers lightweight
  candidate retrieval when prediction service is still uninitialized, then
  falls back to original service path if lightweight loading fails.
- `/api/v1/newstore/predictions` now normalizes historical result files:
  - supports legacy `location.lat/lon` and current `location.latitude/longitude`
  - coerces string `top1_prediction` values to float for stable response-model validation
- Added warmup controls and observability:
  - `POST /api/v1/newstore/warmup` triggers non-blocking background warmup
  - `GET /api/v1/newstore/runtime` exposes runtime snapshot directly
  - health payload includes `warmup` status snapshot (`state/attempts/error/timestamps`)
  - health payload includes `latest_prediction_metrics` with stage timings (`download_satellite`, `image_embedding`, `faiss_search`, `llm_predict`, etc.)
  - optional startup warmup via `TASK2_WARMUP_ON_STARTUP=true`
- Added release fallback switch:
  - `NEWSTORE_FORCE_MOCK_PREDICT=true` forces `/api/v1/newstore/predict` to return mock data
    without touching CLIP/FAISS/LLM heavy链路（用于发布应急降级）。
- Added CLIP runtime hardening for real predict path:
  - `TASK2_CLIP_ISOLATE_PROCESS=true` runs CLIP embedding in a child process
    so worker-level crashes do not terminate the FastAPI process.
  - `TASK2_CLIP_MAX_IMAGE_SIDE` bounds input image side length before embedding.
  - `TASK2_CLIP_EMBED_TIMEOUT_SEC` sets embedding timeout.
  - `TASK2_IMAGE_EMBED_FALLBACK_POLICY=zero` degrades to a zero image vector
    when embedding fails, continuing retrieval with remaining structured features.
