#!/usr/bin/env python3
"""
测试新店铺预测API

使用示例数据测试完整的预测流程
"""

import requests
import json


def test_predict_store():
    """测试预测接口"""
    url = "http://localhost:8000/api/v1/newstore/predict"

    # 测试数据 - 使用前端格式
    test_data = {
        "latitude": 35.6812,
        "longitude": 139.7671,
        "characteristics": {
            "population": 51119667,
            "storeLocation": "Station Front",
            "storeType": "Building",
            "complexFacilities": "Yes",
            "parkingAvailable": "No",
            "storefrontArea": 120,
            "rent": 8000
        },
        "poiCounts": {
            "office": 409,
            "industrialLogistics": 520,
            "educationCulture": 154,
            "tourism": 64,
            "retailDining": 848
        }
    }

    print("发送预测请求...")
    print(f"请求数据: {json.dumps(test_data, indent=2, ensure_ascii=False)}")

    try:
        response = requests.post(url, json=test_data, timeout=60)
        response.raise_for_status()

        result = response.json()
        print("\n预测结果:")
        print("=" * 60)
        print(f"新店铺ID: {result['new_store_id']}")
        print(f"\nTop1预测: ¥{result['top1_prediction']:,.0f}")
        print(f"Top2平均: ¥{result['top2_avg']:,.0f}")
        print(f"Top3平均: ¥{result['top3_avg']:,.0f}")
        print(f"Top4平均: ¥{result['top4_avg']:,.0f}")
        print(f"Top5平均: ¥{result['top5_avg']:,.0f}")

        print("\n相似店铺:")
        for i, store in enumerate(result['similar_stores'], 1):
            print(f"{i}. {store['store_name']} - "
                  f"销量: ¥{store['avg_sales']:,.0f} - "
                  f"相似度: {store['similarity_score']:.2f}")

        print(f"\n预测理由:\n{result['reasoning']}")
        print("=" * 60)

    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}")
    except Exception as e:
        print(f"错误: {e}")


def test_health():
    """测试健康检查"""
    url = "http://localhost:8000/api/v1/newstore/health"

    try:
        response = requests.get(url)
        response.raise_for_status()
        print("健康检查:")
        print(json.dumps(response.json(), indent=2))
    except Exception as e:
        print(f"健康检查失败: {e}")


if __name__ == "__main__":
    print("新店铺预测API测试")
    print("=" * 60)

    # 先检查服务健康状态
    test_health()
    print()

    # 测试预测功能
    test_predict_store()
