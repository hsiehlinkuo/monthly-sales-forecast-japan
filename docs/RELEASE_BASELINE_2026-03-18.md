# Release Baseline (2026-03-18)

## Scope
- 仓库收口（分批提交 + 主分支合并）
- 兼容层清退（内部代码已切离 `api.models` / `api.services`）
- 发布级验证（单测、smoke、轻量压测、重接口探测）
- Task2 真预测稳定性修复（CLIP 进程隔离 + embedding 失败可控降级）

## Git Baseline
- Branch: `main`
- Ahead of `origin/main`: `7` commits
- Key commits:
  - `79f3d65` chore(repo): ignore generated new-store images and prune tracked snapshots
  - `50ce86f` refactor(core): modularize task pipelines and layered API services
  - `9865088` test(qa): add comprehensive regression suite and smoke check tooling
  - `ad1df02` docs(project): consolidate refactor guides integration notes and API contracts
  - `17c1ce6` chore(release): add baseline report and task2 force-mock fallback
  - `8ba7a51` fix(task2): harden clip pipeline with process isolation and embed fallback

## Compatibility Decommission Check
Command:
```bash
rg -n "from api\.models|import api\.models|from api\.services|import api\.services" -S api task1_monthly_prediction task2_newstore_prediction tests
```

Result:
- `api/` 与任务实现目录已无兼容层依赖
- 仅测试保留兼容导入验证（`tests/test_models_compat.py`, `tests/test_services_facade.py` 等）

## Validation Results

### 1) Full Unit Tests
Command:
```bash
python -m unittest discover -s tests -q
```
Result:
- `Ran 220 tests ... OK`

### 2) API Smoke (Lightweight)
Command:
```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --timeout 30
```
Result:
- `9/9 passed`

### 3) Lightweight Concurrency Pressure
Command profile:
- endpoints: `/health`, `/api/v1/monthly/runs/overview`, `/api/v1/newstore/runtime`, `/api/v1/newstore/candidate-stores/商业`
- total requests: `120`
- workers: `12`

Result:
- success: `120/120`
- estimated throughput: `703.81 req/s`
- latency p50: `6.16 ms`
- latency p95: `110.20 ms`
- max latency: `113.11 ms`

### 4) Heavy Endpoint Probing

#### Task1 `predict-now`
Command:
```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --timeout 180 --run-task1-predict-now
```
Result:
- `HTTP 200`
- 耗时约 `174618 ms`（≈174.6s）

#### Task2 `predict`（真实链路）
Command:
```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --run-task2-predict --timeout 180
```
Result:
- `10/10 passed`
- `task2 predict`: `HTTP 200`, 约 `152355 ms`
- 无 `RemoteDisconnected`，服务进程保持存活

## Release Gate Decision
- **Task1**: pass（功能正确；重接口需预留更高超时）
- **Task2**: pass（真实 `/predict` 已恢复稳定）

## Runtime Guardrails
- 应急开关（保留）：
  - `NEWSTORE_FORCE_MOCK_PREDICT=true`
  - 用于发布窗口应急降级
- 运行稳态开关（推荐默认开启）：
  - `TASK2_CLIP_ISOLATE_PROCESS=true`
  - `TASK2_CLIP_MAX_IMAGE_SIDE=1024`
  - `TASK2_CLIP_EMBED_TIMEOUT_SEC=45`
  - `TASK2_IMAGE_EMBED_FALLBACK_POLICY=zero`

## Recommended Next Actions
1. 预发布/生产再跑一轮真实数据压测并固化 SLA（Task1/Task2 重接口延迟阈值）。
2. 稳定观察通过后，逐步下线兼容门面（`api/models.py`, `api/services.py`）。
3. 保留 `NEWSTORE_FORCE_MOCK_PREDICT` 作为回滚保险，但默认关闭。
