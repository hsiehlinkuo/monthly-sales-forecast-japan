# Logging System Update Notes

## Updated On

2026-03-14

## What Changed

### 1. Added a unified logging utility

`api/logger.py` now provides a shared set of logging helpers:

```python
from api.logger import log_info, log_warning, log_error, log_success, log_debug

log_info("This is an info log")
log_success("Operation completed successfully")
log_warning("Warning message")
log_error("Operation failed")
log_debug("Debug message")
```

### 2. Log format

All logs now include timestamps:

```text
[2026-03-14 12:53:21] [INFO] This is an INFO log
[2026-03-14 12:53:21] [SUCCESS] Operation completed successfully
[2026-03-14 12:53:21] [WARNING] Warning message
[2026-03-14 12:53:21] [ERROR] Operation failed
```

### 3. Updated files

#### API layer
- `api/services.py` - business service logic
- `api/routers/task1_monthly.py` - Task 1 router
- `api/routers/task2_newstore.py` - Task 2 router

#### Task 1: monthly sales forecasting
- `task1_monthly_prediction/nodes/predict.py` - prediction node
- `task1_monthly_prediction/run.py` - main runtime entry
- `task1_monthly_prediction/nodes/data_check.py` - data validation
- `task1_monthly_prediction/nodes/load_month.py` - monthly data loader
- `task1_monthly_prediction/nodes/evaluate.py` - evaluation node
- `task1_monthly_prediction/nodes/data_prepare.py` - data preparation
- `task1_monthly_prediction/nodes/reflect.py` - reflection node
- `task1_monthly_prediction/api_adapter.py` - API adapter
- `task1_monthly_prediction/graph.py` - workflow graph
- `task1_monthly_prediction/utils/data_loader.py` - data loader
- `task1_monthly_prediction/utils/llm_client.py` - LLM client
- `task1_monthly_prediction/utils/data_checker.py` - data checker

#### Task 2: new store forecasting
- `task2_newstore_prediction/services/prediction_service.py` - prediction service
- `task2_newstore_prediction/services/llm_service.py` - LLM service
- `task2_newstore_prediction/services/clip_service.py` - CLIP service
- `task2_newstore_prediction/services/faiss_service.py` - FAISS service
- `task2_newstore_prediction/services/satellite_service.py` - satellite image service

### 4. Replacement rules

| Original code | Replace with |
|---|---|
| `print(f"✓ {msg}")` | `log_success(f"✓ {msg}")` |
| `print(f"⚠ {msg}")` | `log_warning(f"⚠ {msg}")` |
| `print(f"✗ {msg}")` | `log_error(f"✗ {msg}")` |
| `print(f"Error: {msg}")` | `log_error(f"Error: {msg}")` |
| `print(f"Warning: {msg}")` | `log_warning(f"Warning: {msg}")` |
| `print(f"{msg}")` | `log_info(f"{msg}")` |

### 5. Usage examples

#### Basic usage

```python
from api.logger import log_info, log_success, log_error

# Info log
log_info("Start processing store data...")

# Success log
log_success(f"Store {store_id} finished successfully")

# Error log
log_error(f"Store {store_id} failed: {error}")
```

#### In a prediction workflow

```python
log_info("=" * 70)
log_info("Starting new-store prediction workflow")
log_info("=" * 70)

log_info("[1/7] Generating store ID...")
store_id = generate_store_id()
log_success(f"Generated store ID: {store_id}")

log_info("[2/7] Downloading satellite image...")
log_info(f"Location: ({lat:.4f}, {lon:.4f})")
# ... processing ...
log_success(f"Satellite image saved to: {path}")
```

### 6. Testing

Run the test script to validate logging behavior:

```bash
python3 test_logger.py
```

Expected output:

```text
[2026-03-14 12:53:21] [INFO] This is an INFO log
[2026-03-14 12:53:21] [SUCCESS] This is a SUCCESS log
[2026-03-14 12:53:21] [WARNING] This is a WARNING log
[2026-03-14 12:53:21] [ERROR] This is an ERROR log
```

### 7. Benefits

1. **Consistent formatting**: every log line includes a timestamp.
2. **Clear severity levels**: easier to triage issues quickly.
3. **Better debugging**: timestamps help pinpoint slow stages and failures.
4. **Production-ready output**: easier to ship logs into collection and analysis tools.

### 8. Suggested future improvements

1. **Write logs to files**

```python
import logging
logging.basicConfig(
    filename="api.log",
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s"
)
```

2. **Add log rotation**

```python
from logging.handlers import RotatingFileHandler
handler = RotatingFileHandler("api.log", maxBytes=10 * 1024 * 1024, backupCount=5)
```

3. **Use structured logs**

```python
import json
log_data = {
    "timestamp": datetime.now().isoformat(),
    "level": "INFO",
    "message": "Operation completed",
    "store_id": store_id,
}
print(json.dumps(log_data))
```

4. **Integrate a log platform**

Connect the project to tools such as ELK or Splunk.

### 9. Notes

1. New code should use `log_*` helpers instead of `print`.
2. Keep log messages concise and easy to scan.
3. Do not write sensitive data such as API keys into logs.
4. Adjust log levels in production to reduce noise if needed.

### 10. Rollback plan

If you need to revert to plain `print` temporarily:

```bash
# Back up current changes
git stash

# Restore an earlier commit
git checkout <commit-hash>
```

Or swap the logger implementation back to `print`:

```python
def log_info(msg):
    print(msg)
```
