#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务器配置检查脚本
在服务器上运行此脚本以诊断配置问题
"""
import os
import sys
from pathlib import Path

def check_directories():
    """检查目录结构"""
    print("=" * 60)
    print("1. 检查目录结构")
    print("=" * 60)
    
    required_dirs = [
        "results",
        "results/predictions",
        "results/reflections",
        "data",
        "data/processed",
        "data/raw",
        "sales_prediction",
        "api"
    ]
    
    all_ok = True
    for dir_path in required_dirs:
        p = Path(dir_path)
        exists = p.exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {dir_path}")
        if not exists:
            all_ok = False
            print(f"     需要创建: mkdir -p {dir_path}")
    
    return all_ok

def check_python_modules():
    """检查Python依赖"""
    print("\n" + "=" * 60)
    print("2. 检查Python依赖")
    print("=" * 60)
    
    required_modules = [
        'fastapi',
        'uvicorn',
        'pydantic',
        'pandas',
        'openai',
        'numpy',
        'dotenv',
        'openpyxl'
    ]
    
    all_ok = True
    missing_modules = []
    
    for module in required_modules:
        try:
            __import__(module)
            print(f"  ✓ {module}")
        except ImportError:
            print(f"  ✗ {module} (未安装)")
            all_ok = False
            missing_modules.append(module)
    
    if missing_modules:
        print(f"\n  需要安装: pip install {' '.join(missing_modules)}")
    
    return all_ok

def check_env_config():
    """检查环境配置"""
    print("\n" + "=" * 60)
    print("3. 检查环境配置")
    print("=" * 60)
    
    env_file = Path("sales_prediction/.env")
    
    if not env_file.exists():
        print(f"  ✗ {env_file} 不存在")
        print(f"     需要创建配置文件")
        return False
    
    print(f"  ✓ {env_file} 存在")
    
    # 尝试加载环境变量
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
        
        api_key = os.getenv('LLM_API_KEY')
        if api_key and api_key != 'your_openai_api_key_here':
            print(f"  ✓ LLM_API_KEY 已配置 (长度: {len(api_key)})")
            return True
        else:
            print(f"  ✗ LLM_API_KEY 未正确配置")
            return False
    except Exception as e:
        print(f"  ✗ 加载环境变量失败: {e}")
        return False

def check_data_files():
    """检查数据文件"""
    print("\n" + "=" * 60)
    print("4. 检查数据文件")
    print("=" * 60)
    
    data_files = [
        "data/raw/traffic/matched_with_meshdata_results.csv",
    ]
    
    all_ok = True
    for file_path in data_files:
        p = Path(file_path)
        exists = p.exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {file_path}")
        if not exists:
            all_ok = False
    
    # 检查处理后的数据
    processed_dir = Path("data/processed")
    if processed_dir.exists():
        shops = list(processed_dir.glob("shop_*"))
        print(f"  ✓ 找到 {len(shops)} 个店铺数据目录")
    else:
        print(f"  ✗ data/processed 目录不存在")
        all_ok = False
    
    return all_ok

def check_api_files():
    """检查API文件"""
    print("\n" + "=" * 60)
    print("5. 检查API文件")
    print("=" * 60)
    
    api_files = [
        "api/main.py",
        "api/models.py",
        "api/services.py",
        "api/config.py",
        "api/requirements.txt"
    ]
    
    all_ok = True
    for file_path in api_files:
        p = Path(file_path)
        exists = p.exists()
        status = "✓" if exists else "✗"
        print(f"  {status} {file_path}")
        if not exists:
            all_ok = False
    
    return all_ok

def check_prediction_script():
    """检查预测脚本"""
    print("\n" + "=" * 60)
    print("6. 检查预测脚本")
    print("=" * 60)
    
    script_file = Path("sales_prediction/run.py")
    config_file = Path("sales_prediction/config.py")
    
    all_ok = True
    
    if script_file.exists():
        print(f"  ✓ {script_file}")
    else:
        print(f"  ✗ {script_file} 不存在")
        all_ok = False
    
    if config_file.exists():
        print(f"  ✓ {config_file}")
    else:
        print(f"  ✗ {config_file} 不存在")
        all_ok = False
    
    return all_ok

def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("服务器配置检查")
    print("=" * 60)
    print(f"当前目录: {Path.cwd()}")
    print(f"Python版本: {sys.version}")
    print()
    
    results = {
        "目录结构": check_directories(),
        "Python依赖": check_python_modules(),
        "环境配置": check_env_config(),
        "数据文件": check_data_files(),
        "API文件": check_api_files(),
        "预测脚本": check_prediction_script()
    }
    
    print("\n" + "=" * 60)
    print("检查结果汇总")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        print(f"  {status} - {name}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有检查通过！服务器配置正常")
        print("=" * 60)
        return 0
    else:
        print("✗ 存在配置问题，请根据上述提示修复")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
