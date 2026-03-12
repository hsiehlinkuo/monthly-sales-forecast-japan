#!/usr/bin/env python3
"""
测试任务2新店铺预测API

测试流程：
1. 提供一个新店铺的位置（经纬度）
2. API会下载卫星图
3. 使用CLIP生成embedding
4. 在FAISS索引中找到相似店铺
5. 使用LLM生成预测报告
"""

import requests
import json

# API配置
API_BASE_URL = "http://localhost:8000"

def test_new_store_prediction():
    """测试新店铺预测"""
    print("=" * 60)
    print("测试任务2：新店铺销量预测")
    print("=" * 60)
    
    # 测试数据：东京某个位置
    test_data = {
        "latitude": 35.6762,
        "longitude": 139.6503,
        "characteristics": {
            "population": 50000,
            "storeLocation": "駅前",
            "storeType": "1",
            "complexFacilities": "有",
            "parkingAvailable": "有",
            "storefrontArea": 150.0,
            "rent": 500000
        },
        "poiCounts": {
            "office": 100,
            "industrialLogistics": 20,
            "educationCulture": 50,
            "tourism": 30,
            "retailDining": 150
        }
    }
    
    print("\n测试数据:")
    print(f"位置: ({test_data['latitude']}, {test_data['longitude']})")
    print(f"店铺特征: {test_data['characteristics']}")
    print(f"POI统计: {test_data['poiCounts']}")
    
    print("\n发送预测请求...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/v1/newstore/predict",
            json=test_data,
            timeout=300  # 5分钟超时（下载卫星图+LLM预测需要时间）
        )
        
        if response.status_code == 200:
            result = response.json()
            print("\n✓ 预测成功！")
            print("\n预测结果:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"\n✗ 预测失败")
            print(f"状态码: {response.status_code}")
            print(f"错误信息: {response.text}")
            
    except requests.exceptions.Timeout:
        print("\n✗ 请求超时（可能是下载卫星图需要较长时间）")
    except requests.exceptions.ConnectionError:
        print("\n✗ 无法连接到API服务器")
        print("请确保API服务正在运行: python -m uvicorn api.main:app --host 0.0.0.0 --port 8000")
    except Exception as e:
        print(f"\n✗ 发生错误: {e}")

if __name__ == "__main__":
    test_new_store_prediction()
