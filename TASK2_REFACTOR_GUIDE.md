# Task2 Refactor Guide

## Scope

This guide documents the current refactor baseline for Task2 new-store prediction:

- API request mapping and normalization unified to one source of truth
- LLM orchestration split into reusable components
- FAISS retrieval pipeline split into clear stages
- API input validation tightened at the schema boundary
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
  - Aggregation and persistence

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
  - Candidate-ID filtering
  - Query normalization
  - Search-k strategy
  - Similar-store collection and trimming

## Test Baseline

Current test coverage includes:
- request mapper tests
- converter tests
- FAISS component and service tests
- LLM component and service tests
- prediction service tests
- API service-layer and endpoint tests

All tests must pass before merging new changes.

## Change Rules

- Keep behavior stable first, then optimize.
- Add tests whenever modifying mapping, normalization, or prompt rules.
- Do not duplicate location/type/Yes-No dictionaries outside the mapper layer.
- For new input fields, update the mapper first and reuse it downstream.

## Reliability Guardrails Added

- Schema validation now enforces:
  - `latitude` in `[-90, 90]`
  - `longitude` in `[-180, 180]`
  - `population`, `storefrontArea`, and `rent` > 0
  - POI counts >= 0
  - required text fields remain non-empty after trim
- Task2 services no longer mutate `sys.path`; imports rely on package structure.
- Prediction-service initialization is lazy and timeout-bounded:
  - initialization uses a shared background thread instead of repeated concurrent cold starts
  - initialization timeout is controlled by `NEWSTORE_INIT_TIMEOUT_SEC`
- `/api/v1/newstore/predictions` now normalizes historical result files:
  - supports legacy `location.lat/lon`
  - supports current `location.latitude/longitude`
  - coerces string `top1_prediction` values to `float` for stable response-model validation
- Prediction execution is deadline-bounded:
  - the total budget is controlled by `NEWSTORE_PREDICT_TIMEOUT_SEC`
  - initialization timeout returns `503`
  - prediction timeout returns `504`
- Deleting a stored prediction now also cleans up generated artifacts tied to that prediction record.
