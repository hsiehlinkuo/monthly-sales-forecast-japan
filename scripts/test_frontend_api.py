#!/usr/bin/env python3
"""
测试前端格式的API请求
"""

import requests
import json


def test_frontend_format():
    """测试前端格式的预测接口"""
    url = "http://localhost:8000/predict-store"

    # 前端格式的测试数据
    test_data = {
        "latitude": 35.689487,
        "longitude": 139.691706,
        "characteristics": {
            "population": 15000,
            "storeLocation": "商业",
            "storeType": "1",
            "complexFacilities": "有",
            "parkingAvailable": "无",
            "storefrontArea": 120,
            "rent": 350000
        },
        "poiCounts": {
            "office": 45,
            "industrialLogistics": 12,
            "educationCulture": 8,
            "tourism": 3,
            "retailDining": 120
        }
    }

    print("=" * 60)
    print("测试前端格式API")
    print("=" * 60)
    print("\n发送预测请求...")
    print(f"请求数据:\n{json.dumps(test_data, indent=2, ensure_ascii=False)}")

    try:
        response = requests.post(url, json=test_data, timeout=60)
        response.raise_for_status()

        result = response.json()
        print("\n✓ 预测成功!")
        print("=" * 60)
        print(f"新店铺ID: {result['new_store_id']}")
        print(f"\n预测销售额:")
        print(f"  Top1预测: ¥{result['top1_prediction']:,.0f}")
        print(f"  Top2平均: ¥{result['top2_avg']:,.0f}")
        print(f"  Top3平均: ¥{result['top3_avg']:,.0f}")
        print(f"  Top4平均: ¥{result['top4_avg']:,.0f}")
        print(f"  Top5平均: ¥{result['top5_avg']:,.0f}")

        print("\n相似店铺:")
        for i, store in enumerate(result['similar_stores'], 1):
            print(f"  {i}. {store['store_name']}")
            print(f"     销量: ¥{store['avg_sales']:,.0f}")
            print(f"     相似度: {store['similarity_score']:.2f}")

        print(f"\n预测理由:\n{result['reasoning']}")
        print("=" * 60)

    except requests.exceptions.RequestException as e:
        print(f"\n✗ 请求失败: {e}")
    except Exception as e:
        print(f"\n✗ 错误: {e}")


def test_health():
    """测试健康检查"""
    url = "http://localhost:8000/health"

    try:
        response = requests.get(url)
        response.raise_for_status()
        result = response.json()
        print("健康检查:")
        print(f"  状态: {result['status']}")
        print(f"  FAISS索引已加载: {result['faiss_loaded']}")
        return True
    except Exception as e:
        print(f"健康检查失败: {e}")
        return False


if __name__ == "__main__":
    print("新店铺预测API测试 - 前端格式")
    print("=" * 60)

    # 先检查服务健康状态
    if test_health():
        print()
        # 测试预测功能
        test_frontend_format()
    else:
        print("\n服务未启动，请先运行: python -m new_store_prediction.main")
