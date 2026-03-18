# Release Baseline (2026-03-18)

## Scope
- 仓库收口（分批提交完成）
- 兼容层清退（内部代码已切离 `api.models` / `api.services`）
- 发布级验证（单测、smoke、轻量压测、重接口探测）

## Git Baseline
- Branch: `codex/refactor-closure-and-release`
- New commits:
  - `79f3d65` chore(repo): ignore generated new-store images and prune tracked snapshots
  - `50ce86f` refactor(core): modularize task pipelines and layered API services
  - `9865088` test(qa): add comprehensive regression suite and smoke check tooling
  - `ad1df02` docs(project): consolidate refactor guides integration notes and API contracts

## Compatibility Decommission Check
Command:
```bash
rg -n "from api\.models|import api\.models|from api\.services|import api\.services" -S api task1_monthly_prediction task2_newstore_prediction tests
```

Result: `api/` 与任务实现目录已无兼容层依赖，仅测试仍保留兼容导入验证。

## Validation Results

### 1) Full Unit Tests
Command:
```bash
python -m unittest discover -s tests -q
```
Result:
- `Ran 217 tests ... OK`

### 2) API Smoke (Lightweight)
Command:
```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --timeout 20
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
- `10/10 passed`
- `task1 predict-now`: `HTTP 200`, `174618 ms` (≈174.6s)

#### Task2 `predict`
Command:
```bash
python scripts/smoke_api_checks.py --base-url http://127.0.0.1:8000 --timeout 90 --run-task2-predict
```
Result:
- `9/10 passed`
- `task2 predict`: failed with `RemoteDisconnected` (~20s), request connection aborted.
- 观测到服务进程在该请求处理期间退出（日志停留在 CLIP 图像预处理阶段）。

## Release Gate Decision
- **Task1**: pass (功能正确，但重接口时延较高，需前端/网关超时配合)。
- **Task2**: **blocked** for real predict path（`/api/v1/newstore/predict` 重链路稳定性不足）。

## Mitigation Added
- 新增应急降级开关：
  - env: `NEWSTORE_FORCE_MOCK_PREDICT=true`
  - 行为：Task2 `/predict` 强制返回 mock，不触发 CLIP/FAISS/LLM 重链路。
  - 用途：发布窗口内保障可用性，待重链路稳定后关闭。

## Recommended Next Actions
1. 针对 Task2 重链路做专项排障（优先定位 CLIP 预处理阶段退出原因）。
2. 未修复前，生产启用 `NEWSTORE_FORCE_MOCK_PREDICT=true` 并标记接口为降级模式。
3. 为 Task1 `predict-now` 单独配置更高超时（建议 `>= 240s`）或改为异步任务回执模式。
