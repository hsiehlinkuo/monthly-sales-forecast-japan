#!/usr/bin/env python3
"""
任务1：月度销量预测API测试脚本
测试统一API端点: /api/v1/monthly/*
"""

import requests
import json
from typing import Dict, Any


# 使用统一端点
BASE_URL = "http://localhost:8000"
STORES_ENDPOINT = f"{BASE_URL}/api/v1/monthly/stores"
STORE_INFO_ENDPOINT = f"{BASE_URL}/api/v1/monthly/stores/{{store_id}}"
PREDICTION_ENDPOINT = f"{BASE_URL}/api/v1/monthly/prediction/{{store_id}}"


def test_health_check():
    """测试健康检查端点"""
    print("\n=== 测试健康检查 ===")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False


def test_get_stores():
    """测试获取店铺列表"""
    print("\n=== 测试获取店铺列表 ===")
    try:
        response = requests.get(STORES_ENDPOINT)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            stores = response.json()
            print(f"店铺数量: {len(stores)}")
            if stores:
                print(f"第一个店铺: {json.dumps(stores[0], indent=2, ensure_ascii=False)}")
        else:
            print(f"响应: {response.text}")
        
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False


def test_get_store_info(store_id: str = "271122"):
    """测试获取店铺信息"""
    print(f"\n=== 测试获取店铺信息 (店铺ID: {store_id}) ===")
    try:
        url = STORE_INFO_ENDPOINT.format(store_id=store_id)
        response = requests.get(url)
        print(f"状态码: {response.status_code}")
        print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False


def test_get_prediction(store_id: str = "271122"):
    """测试获取预测报告"""
    print(f"\n=== 测试获取预测报告 (店铺ID: {store_id}) ===")
    try:
        url = PREDICTION_ENDPOINT.format(store_id=store_id)
        response = requests.get(url)
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"报告状态: {result.get('status')}")
            if result.get('status') == 'exists':
                print(f"店铺ID: {result.get('store_id')}")
                print(f"预测月份数: {len(result.get('predictions', []))}")
        else:
            print(f"响应: {response.text}")
        
        return response.status_code == 200
    except Exception as e:
        print(f"错误: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("任务1 API测试 - 统一端点")
    print("=" * 50)
    
    # 测试健康检查
    health_ok = test_health_check()
    
    # 测试店铺列表
    stores_ok = test_get_stores()
    
    # 测试店铺信息
    store_info_ok = test_get_store_info()
    
    # 测试预测报告
    prediction_ok = test_get_prediction()
    
    # 总结
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)
    print(f"健康检查: {'✓ 通过' if health_ok else '✗ 失败'}")
    print(f"店铺列表: {'✓ 通过' if stores_ok else '✗ 失败'}")
    print(f"店铺信息: {'✓ 通过' if store_info_ok else '✗ 失败'}")
    print(f"预测报告: {'✓ 通过' if prediction_ok else '✗ 失败'}")
    
    if health_ok and stores_ok and store_info_ok and prediction_ok:
        print("\n所有测试通过！")
        exit(0)
    else:
        print("\n部分测试失败！")
        exit(1)
