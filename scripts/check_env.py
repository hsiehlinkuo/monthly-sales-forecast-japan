#!/usr/bin/env python3
"""
环境变量检查脚本
检查所有必需的环境变量是否正确配置
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载.env文件
root_dir = Path(__file__).resolve().parent.parent
env_file = root_dir / ".env"

if not env_file.exists():
    print(f"❌ 错误: .env文件不存在")
    print(f"   路径: {env_file}")
    print(f"   请复制.env.example为.env并配置必要的环境变量")
    sys.exit(1)

load_dotenv(env_file)

print("=" * 60)
print("环境变量检查")
print("=" * 60)
print()

# 定义必需的环境变量
required_vars = {
    "MAPBOX_TOKEN": "Mapbox API Token（任务2：下载卫星图）",
    "OPENAI_API_KEY": "OpenAI API Key（任务2：LLM预测）",
    "LLM_API_KEY": "LLM API Key（任务1：月度预测）",
}

optional_vars = {
    "OPENAI_BASE_URL": "OpenAI API Base URL",
    "LLM_BASE_URL": "LLM API Base URL",
    "LLM_MODEL": "LLM模型名称",
    "METADATA_PATH": "店铺元数据文件路径",
    "TASK2_RF_SOURCE_CSV": "任务2筛店数据路径",
    "TASK2_RF_IMAGE_DIR": "任务2地图图像目录",
    "API_HOST": "API服务器地址",
    "API_PORT": "API服务器端口",
}

all_ok = True

# 检查必需的环境变量
print("必需的环境变量:")
print("-" * 60)
for var, desc in required_vars.items():
    value = os.getenv(var)
    if value:
        # 只显示前20个字符
        masked_value = value[:20] + "..." if len(value) > 20 else value
        print(f"✓ {var:20s} = {masked_value}")
        print(f"  {desc}")
    else:
        print(f"❌ {var:20s} = (未设置)")
        print(f"  {desc}")
        all_ok = False
    print()

# 检查可选的环境变量
print()
print("可选的环境变量:")
print("-" * 60)
for var, desc in optional_vars.items():
    value = os.getenv(var)
    if value:
        print(f"✓ {var:20s} = {value}")
    else:
        print(f"  {var:20s} = (使用默认值)")
    print(f"  {desc}")
    print()

# 检查文件路径
print()
print("文件路径检查:")
print("-" * 60)

metadata_path = Path(os.getenv("METADATA_PATH", "vector_db/store_metadata.csv"))
task2_source_csv = Path(
    os.getenv(
        "TASK2_RF_SOURCE_CSV",
        str(root_dir / "data" / "task2" / "df_final_with_variance_fixed_noemb.csv"),
    )
)
task2_image_dir = Path(
    os.getenv(
        "TASK2_RF_IMAGE_DIR",
        str(root_dir / "data" / "task2" / "map"),
    )
)

if metadata_path.exists():
    print(f"✓ 元数据文件: {metadata_path}")
else:
    print(f"⚠ 元数据文件不存在: {metadata_path}")
    print(f"  任务2功能可能无法正常工作")

if task2_source_csv.exists():
    print(f"✓ Task2筛店CSV: {task2_source_csv}")
else:
    print(f"⚠ Task2筛店CSV不存在: {task2_source_csv}")
    print(f"  任务2功能可能无法正常工作")

if task2_image_dir.exists():
    print(f"✓ Task2地图目录: {task2_image_dir}")
else:
    print(f"⚠ Task2地图目录不存在: {task2_image_dir}")
    print(f"  任务2功能可能无法正常工作")

print()
print("=" * 60)
if all_ok:
    print("✓ 所有必需的环境变量已正确配置")
    sys.exit(0)
else:
    print("❌ 部分环境变量未配置，请检查.env文件")
    sys.exit(1)
