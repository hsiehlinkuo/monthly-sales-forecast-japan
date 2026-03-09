"""
API 测试示例
演示如何调用各个接口
"""
import requests
import json

BASE_URL = "http://localhost:8000"


def test_get_all_stores():
    """测试获取所有店铺"""
    print("\n=== 测试：获取所有店铺 ===")
    response = requests.get(f"{BASE_URL}/api/stores")
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_get_store_by_id():
    """测试根据ID获取店铺"""
    print("\n=== 测试：根据ID获取店铺 ===")
    store_id = "330155"
    response = requests.get(f"{BASE_URL}/api/stores/{store_id}")
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_search_stores():
    """测试搜索店铺"""
    print("\n=== 测试：搜索店铺 ===")
    keyword = "蒲田"
    response = requests.get(f"{BASE_URL}/api/stores/search", params={"q": keyword})
    print(f"状态码: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")


def test_get_prediction():
    """测试获取预测报告"""
    print("\n=== 测试：获取预测报告 ===")
    store_id = "330155"
    response = requests.get(f"{BASE_URL}/api/prediction/{store_id}")
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"店铺ID: {data['shop_id']}")
        print(f"店铺名称: {data['shop_name']}")
        print(f"训练指标: {json.dumps(data['train_metrics'], indent=2)}")
    else:
        print(f"响应: {response.text}")


def test_batch_prediction():
    """测试批量获取预测报告"""
    print("\n=== 测试：批量获取预测报告 ===")
    payload = {
        "storeIds": ["330155", "271122"]
    }
    response = requests.post(f"{BASE_URL}/api/prediction/batch", json=payload)
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"返回报告数量: {len(data)}")
        for report in data:
            print(f"  - {report['shop_id']}: {report['shop_name']}")
    else:
        print(f"响应: {response.text}")


def test_create_new_store():
    """测试创建新店铺位置"""
    print("\n=== 测试：创建新店铺位置 ===")
    payload = {
        "latitude": 35.6762,
        "longitude": 139.6503,
        "characteristics": {
            "population": 50000,
            "storeLocation": "商业",
            "storeType": "1",
            "complexFacilities": "有",
            "parkingAvailable": "有",
            "storefrontArea": 150,
            "rent": 500000
        },
        "poiCounts": {
            "office": 25,
            "industrialLogistics": 8,
            "educationCulture": 12,
            "tourism": 5,
            "retailDining": 45
        }
    }
    response = requests.post(f"{BASE_URL}/api/new-stores", json=payload)
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"位置ID: {data['positionId']}")
        print(f"相似店铺: {data['similarStores']}")
        return data['positionId']
    else:
        print(f"响应: {response.text}")
        return None


def test_predict_new_store(position_id):
    """测试新店铺预测"""
    print("\n=== 测试：新店铺预测 ===")
    payload = {
        "characteristics": {
            "population": 50000,
            "storeLocation": "商业",
            "storeType": "1",
            "complexFacilities": "有",
            "parkingAvailable": "有",
            "storefrontArea": 150,
            "rent": 500000
        },
        "poiCounts": {
            "office": 25,
            "industrialLogistics": 8,
            "educationCulture": 12,
            "tourism": 5,
            "retailDining": 45
        }
    }
    response = requests.post(f"{BASE_URL}/api/new-stores/{position_id}/predict", json=payload)
    print(f"状态码: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"位置ID: {data['positionId']}")
        print(f"预测置信度: {data['confidence']}")
        print(f"最终预测销量: {data['finalPredictionSales']}")
        print(f"月度预测销量: {data['predictedSales'][:3]}... (前3个月)")
    else:
        print(f"响应: {response.text}")


if __name__ == "__main__":
    print("开始测试 API...")
    print(f"基础URL: {BASE_URL}")
    
    try:
        # 测试店铺管理接口
        test_get_all_stores()
        test_get_store_by_id()
        test_search_stores()
        
        # 测试预测报告接口
        test_get_prediction()
        test_batch_prediction()
        
        # 测试新店铺预测接口
        position_id = test_create_new_store()
        if position_id:
            test_predict_new_store(position_id)
        
        print("\n=== 测试完成 ===")
        
    except requests.exceptions.ConnectionError:
        print("\n错误: 无法连接到API服务器")
        print("请确保API服务器正在运行: python -m api.main")
    except Exception as e:
        print(f"\n错误: {e}")
