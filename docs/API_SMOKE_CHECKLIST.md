# API Smoke Checklist

本清单用于快速确认任务1/任务2核心接口可用。

## 1) 启动服务

```bash
./start_api.sh
```

默认监听 `http://127.0.0.1:8000`。

## 2) 轻量必检项（推荐每次改动后执行）

```bash
python scripts/smoke_api_checks.py
```

默认检查：
- `GET /health`
- `GET /api/v1/monthly/stores`
- `GET /api/v1/monthly/stores/{store_id}`
- `GET /api/v1/monthly/prediction/{store_id}/status`
- `GET /api/v1/newstore/health`
- `GET /api/v1/newstore/runtime`
- `GET /api/v1/newstore/candidate-stores/{location}?limit=5`

可选（治理可观测）：
- `GET /api/v1/monthly/runs/overview?scan_limit=50`
- `GET /api/v1/monthly/runs/dashboard?scan_limit=50&recent_limit=10`
- `GET /api/v1/monthly/runs?limit=5&offset=0`

## 3) 可选重型检查（发布前执行）

```bash
python scripts/smoke_api_checks.py --run-task2-predict --run-task1-predict-now
```

说明：
- 会触发真实预测调用，依赖外部模型/API与网络。
- 可能耗时较长。

## 4) 常用参数

```bash
python scripts/smoke_api_checks.py \
  --base-url http://127.0.0.1:8000 \
  --store-id 330155 \
  --location 商业 \
  --timeout 20
```

可选：触发任务2后台预热（减少首个预测请求冷启动）

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/newstore/warmup?force=false"
```

可选：查看 Task2 运行时状态（预热状态 + 最近一次预测阶段耗时）

```bash
curl "http://127.0.0.1:8000/api/v1/newstore/runtime"
```

## 5) 结果判定

- 全部通过：脚本退出码 `0`
- 任一失败：脚本退出码 `1`
- 服务未启动时会显示 `Connection refused`，先启动 API 再重试
