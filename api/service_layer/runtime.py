import threading
from pathlib import Path

from api.logger import log_info


# 项目根目录 - 使用绝对路径确保在任何工作目录下都能正确找到
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_ROOT = PROJECT_ROOT / "data"
RESULTS_ROOT = PROJECT_ROOT / "results"
REFLECTIONS_ROOT = RESULTS_ROOT / "reflections"
PREDICTIONS_ROOT = RESULTS_ROOT / "predictions"

# 确保目录存在
PREDICTIONS_ROOT.mkdir(parents=True, exist_ok=True)
REFLECTIONS_ROOT.mkdir(parents=True, exist_ok=True)

log_info(f"PROJECT_ROOT: {PROJECT_ROOT}")
log_info(f"PREDICTIONS_ROOT: {PREDICTIONS_ROOT}")

# 用于跟踪任务1正在生成的报告
generating_reports = {}
generating_lock = threading.Lock()

# 任务2旧流程内存存储（兼容保留）
new_stores_db = {}

