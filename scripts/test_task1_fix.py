#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试任务1 API集成修复

验证所有修复的问题是否已解决
"""
import sys
from pathlib import Path

# 添加项目路径
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_1_path_fix():
    """测试1: 验证路径修复"""
    print("\n" + "="*60)
    print("测试1: 验证路径修复")
    print("="*60)
    
    from api.services import generate_prediction_report
    import inspect
    
    source = inspect.getsource(generate_prediction_report)
    
    if "task1_monthly_prediction/run.py" in source:
        print("✅ 路径已修复: task1_monthly_prediction/run.py")
        return True
    elif "sales_prediction/run.py" in source:
        print("❌ 路径仍然错误: sales_prediction/run.py")
        return False
    else:
        print("⚠️  无法确定路径")
        return False


def test_2_config_env():
    """测试2: 验证环境变量配置"""
    print("\n" + "="*60)
    print("测试2: 验证环境变量配置")
    print("="*60)
    
    try:
        sys.path.insert(0, str(PROJECT_ROOT / "task1_monthly_prediction"))
        from task1_monthly_prediction import config
        
        print(f"PROJECT_ROOT: {config.PROJECT_ROOT}")
        print(f"DATA_ROOT: {config.DATA_ROOT}")
        print(f"LLM_API_KEY: {'已设置' if config.LLM_API_KEY else '未设置'}")
        
        # 检查是否支持OPENAI_API_KEY别名
        import os
        if os.getenv("OPENAI_API_KEY") and config.LLM_API_KEY:
            print("✅ 支持OPENAI_API_KEY别名")
        
        print("✅ 配置加载成功")
        return True
        
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False


def test_3_api_adapter():
    """测试3: 验证API适配器"""
    print("\n" + "="*60)
    print("测试3: 验证API适配器")
    print("="*60)
    
    try:
        sys.path.insert(0, str(PROJECT_ROOT / "task1_monthly_prediction"))
        from task1_monthly_prediction.api_adapter import (
            run_prediction_sync,
            run_prediction_async,
            quick_predict,
            quick_predict_async
        )
        
        print("✅ API适配器导入成功")
        print(f"  - run_prediction_sync: {callable(run_prediction_sync)}")
        print(f"  - run_prediction_async: {callable(run_prediction_async)}")
        print(f"  - quick_predict: {callable(quick_predict)}")
        print(f"  - quick_predict_async: {callable(quick_predict_async)}")
        
        return True
        
    except Exception as e:
        print(f"❌ API适配器导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_4_async_service():
    """测试4: 验证异步服务函数"""
    print("\n" + "="*60)
    print("测试4: 验证异步服务函数")
    print("="*60)
    
    try:
        from api.services import generate_prediction_report_async, TASK1_AVAILABLE
        
        print(f"✅ 异步函数导入成功")
        print(f"  - TASK1_AVAILABLE: {TASK1_AVAILABLE}")
        print(f"  - generate_prediction_report_async: {callable(generate_prediction_report_async)}")
        
        return True
        
    except Exception as e:
        print(f"❌ 异步函数导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_5_new_endpoint():
    """测试5: 验证新的API端点"""
    print("\n" + "="*60)
    print("测试5: 验证新的API端点")
    print("="*60)
    
    try:
        # 直接读取文件内容检查
        router_file = PROJECT_ROOT / "api" / "routers" / "task1_monthly.py"
        
        if not router_file.exists():
            print("❌ 路由文件不存在")
            return False
        
        content = router_file.read_text(encoding="utf-8")
        
        if "/prediction/{store_id}/predict-now" in content:
            print("✅ 新端点已添加: /prediction/{store_id}/predict-now")
            
            # 检查是否有predict_now函数
            if "async def predict_now" in content:
                print("✅ predict_now函数已定义")
            
            return True
        else:
            print("❌ 新端点未找到")
            return False
        
    except Exception as e:
        print(f"❌ 端点检查失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_6_path_resolution():
    """测试6: 验证路径解析"""
    print("\n" + "="*60)
    print("测试6: 验证路径解析")
    print("="*60)
    
    try:
        sys.path.insert(0, str(PROJECT_ROOT / "task1_monthly_prediction"))
        from task1_monthly_prediction import config
        
        # 检查关键路径是否存在
        paths_to_check = {
            "PROJECT_ROOT": config.PROJECT_ROOT,
            "DATA_ROOT": config.DATA_ROOT,
            "RESULTS_DIR": config.RESULTS_DIR,
        }
        
        all_ok = True
        for name, path in paths_to_check.items():
            exists = path.exists()
            status = "✅" if exists else "⚠️"
            print(f"{status} {name}: {path} ({'存在' if exists else '不存在'})")
            if name in ["PROJECT_ROOT", "DATA_ROOT"] and not exists:
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"❌ 路径解析失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("任务1 API集成修复 - 测试套件")
    print("="*60)
    
    tests = [
        ("路径修复", test_1_path_fix),
        ("环境变量配置", test_2_config_env),
        ("API适配器", test_3_api_adapter),
        ("异步服务函数", test_4_async_service),
        ("新API端点", test_5_new_endpoint),
        ("路径解析", test_6_path_resolution),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ 测试 '{name}' 异常: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # 打印总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status}: {name}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n🎉 所有测试通过！任务1 API集成修复成功！")
        return 0
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，请检查")
        return 1


if __name__ == "__main__":
    sys.exit(main())
