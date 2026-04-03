# Release Baseline (2026-03-18)

## Scope

- Repository consolidation (batched commits plus merge back to `main`)
- Compatibility-layer retirement (internal code no longer depends on `api.models` / `api.services`)
- Release-level verification (unit tests, smoke checks, lightweight pressure checks, heavy endpoint probing)
- Task 2 real-prediction stability fixes (CLIP process isolation plus controlled embedding fallback)

## Git Baseline

- Branch: `main`
- Ahead of `origin/main`: `7` commits
- Key commits:
  - `79f3d65` chore(repo): ignore generated new-store images and prune tracked snapshots
  - `50ce86f` refactor(core): modularize task pipelines and layered API services
  - `9865088` test(qa): add comprehensive regression suite and smoke check tooling
  - `ad1df02` docs(project): consolidate refactor guides integration notes and API contracts
  - `17c1ce6` chore(release): add baseline report and task2 force-mock fallback
  - `8ba7a51` fix(task2): harden CLIP pipeline with process isolation and embed fallback

## Compatibility Decommission Check

Command:

```bash
rg -n "from api\.models|import api\.models|from api\.services|import api\.services" -S api task1_monthly_prediction task2_newstore_prediction tests
```

Result:
- `api/` and the task implementation directories no longer depend on the compatibility layer
- only tests still keep compatibility-import coverage (`tests/test_models_compat.py`, `tests/test_services_facade.py`, and similar)

## Validation Results

### 1. Full unit tests

Command:

```bash
python -m unittest discover -s tests -q
```

Result:
- `Ran 220 tests ... OK`

### 2. API smoke checks (lightweight)

Command:

```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --timeout 30
```

Result:
- `9/9 passed`

### 3. Lightweight concurrency pressure check

Historical note:
- the original baseline included lightweight probe routes that are no longer part of the active documented API surface
- treat those throughput figures as archival release data, not as a current-route contract

For current lightweight verification, use maintained endpoints such as:
- `/health`
- `/api/v1/monthly/runs/overview`
- `/api/v1/monthly/stores`
- `/api/v1/newstore/predictions`

### 4. Heavy endpoint probing

#### Task1 `predict-now`

Command:

```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --timeout 180 --run-task1-predict-now
```

Result:
- `HTTP 200`
- duration about `174618 ms` (around `174.6s`)

#### Task2 `predict` (real path)

Command:

```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --run-task2-predict --timeout 180
```

Result:
- `10/10 passed`
- `task2 predict`: `HTTP 200`, about `152355 ms`
- no `RemoteDisconnected`, and the service process stayed alive

## Release Gate Decision

- **Task1**: pass (functionally correct; heavy endpoints need a higher timeout budget)
- **Task2**: pass (the real `/predict` path is stable again)

## Runtime Guardrails

- Emergency release switch:
  - `NEWSTORE_FORCE_MOCK_PREDICT=true`
  - intended for rollback or emergency downgrade during a release window
- Recommended steady-state switches:
  - `TASK2_CLIP_ISOLATE_PROCESS=true`
  - `TASK2_CLIP_MAX_IMAGE_SIDE=1024`
  - `TASK2_CLIP_EMBED_TIMEOUT_SEC=45`
  - `TASK2_IMAGE_EMBED_FALLBACK_POLICY=zero`

## Recommended Next Steps

1. Run another round of real-data pressure testing in pre-production or production and formalize SLA thresholds for the heavy Task1 and Task2 endpoints.
2. After a stable observation period, gradually remove the remaining compatibility facades (`api/models.py`, `api/services.py`).
3. Keep `NEWSTORE_FORCE_MOCK_PREDICT` as a rollback safety switch, but leave it disabled by default.
