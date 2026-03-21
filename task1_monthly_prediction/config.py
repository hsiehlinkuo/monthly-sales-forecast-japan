# -*- coding: utf-8 -*-
"""
配置文件
"""
import os
from pathlib import Path

# 加载.env文件 - 优先使用根目录的.env,然后是模块目录的.env
try:
    from dotenv import load_dotenv
    # 先尝试加载项目根目录的.env
    root_env = Path(__file__).resolve().parent.parent / ".env"
    if root_env.exists():
        load_dotenv(root_env)
    # 再加载模块目录的.env (会覆盖重复的配置)
    module_env = Path(__file__).parent / ".env"
    if module_env.exists():
        load_dotenv(module_env)
except ImportError:
    pass

# ========================= LLM API 配置 =========================
LLM_API_KEY = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL")
LLM_MODEL = os.getenv("LLM_MODEL") or os.getenv("OPENAI_MODEL")
LLM_TEMPERATURE = 0.3
LLM_SUPPORTS_VISION = os.getenv("LLM_SUPPORTS_VISION", "true").lower() == "true"

if not LLM_API_KEY:
    raise ValueError(
        "LLM_API_KEY未设置。请在根目录.env文件中配置此变量。\n"
        "参考.env.example文件获取配置模板。\n"
        "可以设置 LLM_API_KEY 或 OPENAI_API_KEY"
    )

if not LLM_BASE_URL:
    raise ValueError(
        "LLM_BASE_URL未设置。请在根目录.env文件中配置此变量。\n"
        "参考.env.example文件获取配置模板。\n"
        "可以设置 LLM_BASE_URL 或 OPENAI_BASE_URL"
    )

if not LLM_MODEL:
    raise ValueError(
        "LLM_MODEL未设置。请在根目录.env文件中配置此变量。\n"
        "参考.env.example文件获取配置模板。\n"
        "可以设置 LLM_MODEL 或 OPENAI_MODEL"
    )

# ========================= 路径配置 =========================
# 使用绝对路径确保从任何位置调用都能正确找到文件
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_ROOT = PROJECT_ROOT / "data"
PROMPT_ROOT = PROJECT_ROOT / "prompts"

# 原始数据路径
RAW_DATA_DIR = DATA_ROOT / "raw"
RAW_SALES_DIR = RAW_DATA_DIR / "sales"
TRAFFIC_CSV = RAW_DATA_DIR / "traffic" / "matched_with_meshdata_results.csv"
PROMOTION_CSV = RAW_DATA_DIR / "promotion" / "HokaTwitter_filtered_marked_with_shop.csv"
SATELLITE_DIR = RAW_DATA_DIR / "satellite"
SHOP_STATS_EXCEL = RAW_DATA_DIR / "shop_sales_stats.xlsx"

# 处理后数据路径
PROCESSED_DATA_DIR = DATA_ROOT / "processed"
MONTHLY_FEATURE_TABLE_PATH = PROCESSED_DATA_DIR / "task1_monthly_features.parquet"

# 输出路径
RESULTS_DIR = PROJECT_ROOT / "results"
PREDICTIONS_DIR = RESULTS_DIR / "predictions"
REFLECTIONS_DIR = RESULTS_DIR / "reflections"

# ========================= 实验配置 =========================
# 训练月份（生成反思记录）- 202204到202402共23个月
TRAIN_MONTHS = [
    "202204", "202205", "202206", "202207", "202208", "202209",
    "202210", "202211", "202212", "202301", "202302", "202303",
    "202304", "202305", "202306", "202307", "202308", "202309",
    "202310", "202311", "202312", "202401", "202402"
]

# 预测月份 - 202403到202502共12个月（预测下个月的销量）
PREDICT_MONTHS = [
    "202403", "202404", "202405", "202406", "202407", "202408",
    "202409", "202410", "202411", "202412", "202501", "202502"
]

# ========================= 有促销数据的店铺 =========================
# 只有以下店铺有促销活动数据
SHOPS_WITH_PROMOTION = {
    "330155": "山陽下市店",
    "282007": "西宮北インター店",
    "272085": "諸口店",
    "274145": "星田店",
    "310112": "立川店",
    "430079": "神水店",
}

# ========================= 销售等级区间 =========================
LEVEL_RANGES = [
    (0, 10_000, 1),
    (10_000, 100_000, 2),
    (100_000, 300_000, 3),
    (300_000, 900_000, 4),
    (900_000, 1_500_000, 5),
    (1_500_000, 2_100_000, 6),
    (2_100_000, 2_700_000, 7),
    (2_700_000, 3_000_000, 8),
    (3_000_000, 3_300_000, 9),
    (3_300_000, 3_600_000, 10),
    (3_600_000, 3_900_000, 11),
    (3_900_000, 4_500_000, 12),
    (4_500_000, 5_100_000, 13),
    (5_100_000, 5_700_000, 14),
    (5_700_000, 6_300_000, 15),
    (6_300_000, 6_900_000, 16),
    (6_900_000, 7_500_000, 17),
    (7_500_000, 8_100_000, 18),
    (8_100_000, 10_000_000, 19),
    (10_000_000, float('inf'), 20),
]

# 销售等级对应的区间平均值（用于最终输出）
LEVEL_TO_SALES = {
    1: 5000,
    2: 55000,
    3: 200000,
    4: 600000,
    5: 1200000,
    6: 1800000,
    7: 2400000,
    8: 2850000,
    9: 3150000,
    10: 3450000,
    11: 3750000,
    12: 4200000,
    13: 4800000,
    14: 5400000,
    15: 6000000,
    16: 6600000,
    17: 7200000,
    18: 7800000,
    19: 9050000,
    20: 10000000,
}


def level_to_midpoint(level: int) -> float:
    """将销售等级转换为区间平均值"""
    return LEVEL_TO_SALES.get(level, 0)
