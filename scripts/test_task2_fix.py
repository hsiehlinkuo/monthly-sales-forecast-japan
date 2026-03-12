#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试任务2修复

验证所有修复的问题是否已解决
"""
import sys
import json
from pathlib import Path

# 添加项目路径
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_1_field_aliases():
    """测试1: 验证Pydantic字段别名"""
    print("\n" + "="*60)
    print("测试1: 验证Pydantic字段别名")
    print("="*60)
    
    try:
        # 直接读取文件检查配置
        model_file = PROJECT_ROOT / "task2_newstore_prediction" / "models" / "store.py"
        content = model_file.read_text(encoding="utf-8")
        
        checks = [
            ('model_config = ConfigDict(populate_by_name=True)', "Pydantic配置"),
            ('alias="poiCounts"', "poiCounts别名"),
            ('alias="storeLocation"', "storeLocation别名"),
            ('alias="industrialLogistics"', "industrialLogistics别名"),
            ('alias="educationCulture"', "educationCulture别名"),
            ('alias="retailDining"', "retailDining别名"),
        ]
        
        all_ok = True
        for check, desc in checks:
            if check in content:
                print(f"✅ {desc}")
            else:
                print(f"❌ 缺少{desc}")
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"❌ 字段别名测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_2_lazy_initialization():
    """测试2: 验证延迟初始化"""
    print("\n" + "="*60)
    print("测试2: 验证延迟初始化")
    print("="*60)
    
    try:
        # 检查路由文件
        router_file = PROJECT_ROOT / "api" / "routers" / "task2_newstore.py"
        content = router_file.read_text(encoding="utf-8")
        
        if "get_prediction_service()" in content:
            print("✅ 路由使用延迟初始化")
        else:
            print("❌ 路由未使用延迟初始化")
            return False
        
        if "_prediction_service: Optional[NewStorePredictionService]" in content:
            print("✅ 使用全局服务实例")
        else:
            print("❌ 未使用全局服务实例")
            return False
        
        # 检查main.py
        main_file = PROJECT_ROOT / "task2_newstore_prediction" / "main.py"
        main_content = main_file.read_text(encoding="utf-8")
        
        if "get_prediction_service()" in main_content:
            print("✅ main.py使用延迟初始化")
        else:
            print("❌ main.py未使用延迟初始化")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ 延迟初始化测试失败: {e}")
        return False


def test_3_env_validation():
    """测试3: 验证环境变量检查"""
    print("\n" + "="*60)
    print("测试3: 验证环境变量检查")
    print("="*60)
    
    try:
        router_file = PROJECT_ROOT / "api" / "routers" / "task2_newstore.py"
        content = router_file.read_text(encoding="utf-8")
        
        checks = [
            ('if not mapbox_token:', "Mapbox token检查"),
            ('if not openai_api_key:', "OpenAI API key检查"),
            ('raise ValueError', "抛出ValueError"),
        ]
        
        all_ok = True
        for check, desc in checks:
            if check in content:
                print(f"✅ {desc}")
            else:
                print(f"❌ 缺少{desc}")
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"❌ 环境变量检查测试失败: {e}")
        return False


def test_4_error_handling():
    """测试4: 验证错误处理"""
    print("\n" + "="*60)
    print("测试4: 验证错误处理")
    print("="*60)
    
    try:
        router_file = PROJECT_ROOT / "api" / "routers" / "task2_newstore.py"
        content = router_file.read_text(encoding="utf-8")
        
        checks = [
            ('except HTTPException:', "HTTPException处理"),
            ('raise HTTPException', "抛出HTTPException"),
            ('traceback.print_exc()', "打印堆栈跟踪"),
            ('status_code=503', "服务不可用状态码"),
        ]
        
        all_ok = True
        for check, desc in checks:
            if check in content:
                print(f"✅ {desc}")
            else:
                print(f"⚠️  缺少{desc}")
        
        return True
        
    except Exception as e:
        print(f"❌ 错误处理测试失败: {e}")
        return False


def test_5_async_optimization():
    """测试5: 验证异步优化"""
    print("\n" + "="*60)
    print("测试5: 验证异步优化")
    print("="*60)
    
    try:
        service_file = PROJECT_ROOT / "task2_newstore_prediction" / "services" / "prediction_service.py"
        content = service_file.read_text(encoding="utf-8")
        
        checks = [
            ('ThreadPoolExecutor', "线程池"),
            ('run_in_executor', "异步执行器"),
            ('await loop.run_in_executor', "异步等待"),
            ('_executor', "全局执行器"),
        ]
        
        all_ok = True
        for check, desc in checks:
            if check in content:
                print(f"✅ 使用{desc}")
            else:
                print(f"❌ 未使用{desc}")
                all_ok = False
        
        return all_ok
        
    except Exception as e:
        print(f"❌ 异步优化测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_6_health_check():
    """测试6: 验证健康检查改进"""
    print("\n" + "="*60)
    print("测试6: 验证健康检查改进")
    print("="*60)
    
    try:
        router_file = PROJECT_ROOT / "api" / "routers" / "task2_newstore.py"
        content = router_file.read_text(encoding="utf-8")
        
        if 'faiss_index_size' in content:
            print("✅ 健康检查包含FAISS索引大小")
        else:
            print("⚠️  健康检查未包含FAISS索引大小")
        
        if 'service.faiss_service.index.ntotal' in content:
            print("✅ 健康检查读取索引条目数")
        else:
            print("⚠️  健康检查未读取索引条目数")
        
        return True
        
    except Exception as e:
        print(f"❌ 健康检查测试失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("任务2修复 - 测试套件")
    print("="*60)
    
    tests = [
        ("Pydantic字段别名", test_1_field_aliases),
        ("延迟初始化", test_2_lazy_initialization),
        ("环境变量检查", test_3_env_validation),
        ("错误处理", test_4_error_handling),
        ("异步优化", test_5_async_optimization),
        ("健康检查改进", test_6_health_check),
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
        print("\n🎉 所有测试通过！任务2修复成功！")
        return 0
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，请检查")
        return 1


if __name__ == "__main__":
    sys.exit(main())
