# Task1 Refactor Guide

## Scope

This file tracks the current Task1 refactor baseline:

- Removed `sys.path` mutation from Task1 runtime modules.
- Unified imports to dual-mode compatibility:
  - script mode (`python task1_monthly_prediction/run.py`)
  - package mode (`import task1_monthly_prediction...`)
- Split `run.py` responsibilities:
  - CLI parsing remains in `run.py`
  - workflow execution and report generation moved to `run_runtime.py`

## Import Strategy

Task1 modules now use:

- primary imports for script mode (`from state import ...`, `from config import ...`)
- fallback imports for package mode (`from task1_monthly_prediction...`)

This keeps legacy invocation methods working while avoiding global path side effects.

## Runtime Entry Structure

- `task1_monthly_prediction/run.py`
  - parser creation
  - argument parsing
  - `main()`
- `task1_monthly_prediction/run_runtime.py`
  - `run_prediction(...)`
  - `generate_annual_report(...)`
  - `get_shop_name(...)`

## Guardrails

- Keep business logic unchanged when refactoring structure.
- Add tests whenever changing CLI flow, service loading, or fallback paths.
- Prefer package-safe imports and avoid introducing new `sys.path` edits.

## Observability and Governance APIs

Task1 run-governance data under `results/runs/<run_id>` is now available through API endpoints:

- `GET /api/v1/monthly/runs/overview`
- `GET /api/v1/monthly/runs/dashboard`
- `GET /api/v1/monthly/runs`
- `GET /api/v1/monthly/runs/{run_id}/manifest`
- `GET /api/v1/monthly/runs/{run_id}/progress`
- `GET /api/v1/monthly/runs/{run_id}/events`
- `GET /api/v1/monthly/runs/{run_id}/checkpoints`
- `GET /api/v1/monthly/runs/{run_id}/checkpoints/{stage}`

Use cases:

- The frontend can render run lists and stage status directly.
- Troubleshooting can locate failed stages and inspect structured events.
- Checkpoint snapshots can be loaded by stage to support recovery analysis.
