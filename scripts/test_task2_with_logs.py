#!/usr/bin/env python3
"""
测试任务2新店铺预测API - 带详细日志
"""

import requests
import json
import time

# API配置
API_BASE_URL = "http://localhost:8000"

def test_new_store_prediction():
    """测试新店铺预测 - 带详细进度"""
    print("=" * 70)
    print("测试任务2：新店铺销量预测（带详细日志）")
    print("=" * 70)
    
    # 测试数据：东京某个位置（駅前类型）
    test_data = {
        "latitude": 35.6812,
        "longitude": 139.7671,
        "characteristics": {
            "population": 80000,
            "storeLocation": "Station Front",
            "storeType": "Building",
            "complexFacilities": "Yes",
            "parkingAvailable": "No",
            "storefrontArea": 180.0,
            "rent": 600000
        },
        "poiCounts": {
            "office": 200,
            "industrialLogistics": 30,
            "educationCulture": 60,
            "tourism": 50,
            "retailDining": 250
        }
    }
    
    print("\n测试数据:")
    print(f"  位置: 东京站附近 ({test_data['latitude']}, {test_data['longitude']})")
    print(f"  店铺类型: {test_data['characteristics']['storeLocation']} - {test_data['characteristics']['storeType']}")
    print(f"  人口: {test_data['characteristics']['population']}")
    print(f"  店面面积: {test_data['characteristics']['storefrontArea']} m²")
    print(f"  租金: ¥{test_data['characteristics']['rent']}")
    
    print("\n" + "=" * 70)
    print("开始预测流程...")
    print("=" * 70)
    
    print("\n[1/6] 发送预测请求到API...")
    start_time = time.time()
    
    try:
        print("  → 连接到 API...")
        response = requests.post(
            f"{API_BASE_URL}/api/v1/newstore/predict",
            json=test_data,
            timeout=600,  # 10分钟超时
            stream=False
        )
        
        elapsed = time.time() - start_time
        print(f"  ✓ 收到响应 (耗时: {elapsed:.1f}秒)")
        
        if response.status_code == 200:
            print("\n[2/6] 解析预测结果...")
            result = response.json()
            
            print("\n" + "=" * 70)
            print("预测成功！")
            print("=" * 70)
            
            # 显示结果摘要
            print("\n预测结果摘要:")
            print(f"  新店铺ID: {result.get('new_store_id', 'N/A')}")
            print(f"  Top1预测: ¥{result.get('top1_prediction', 0):,.0f}")
            print(f"  Top2平均: ¥{result.get('top2_avg', 0):,.0f}")
            print(f"  Top3平均: ¥{result.get('top3_avg', 0):,.0f}")
            print(f"  Top4平均: ¥{result.get('top4_avg', 0):,.0f}")
            print(f"  Top5平均: ¥{result.get('top5_avg', 0):,.0f}")
            
            # 显示相似店铺
            print("\n相似店铺 (Top 5):")
            similar_stores = result.get('similar_stores', [])
            for i, store in enumerate(similar_stores[:5], 1):
                print(f"\n  [{i}] {store.get('store_name', 'N/A')}")
                print(f"      店铺ID: {store.get('store_id', 'N/A')}")
                print(f"      相似度: {store.get('similarity_score', 0):.3f}")
                print(f"      历史销售额: ¥{store.get('avg_sales', 0):,.0f}")
                if store.get('predicted_sales'):
                    print(f"      基于此店预测: ¥{store.get('predicted_sales', 0):,.0f}")
            
            # 显示推理过程（如果有）
            if 'reasoning' in result and result['reasoning']:
                print("\n推理过程:")
                print(f"  {result['reasoning'][:500]}...")
            
            print("\n" + "=" * 70)
            print("✓ 测试完成")
            print("=" * 70)
            
        else:
            print(f"\n✗ 预测失败")
            print(f"  状态码: {response.status_code}")
            print(f"  错误信息: {response.text[:500]}")
            
    except requests.exceptions.Timeout:
        elapsed = time.time() - start_time
        print(f"\n✗ 请求超时 (已等待 {elapsed:.1f}秒)")
        print("  可能原因:")
        print("    1. 下载卫星图需要时间")
        print("    2. CLIP模型处理图像需要时间")
        print("    3. LLM预测需要时间（5个相似店铺，串行调用）")
        print("\n  建议: 检查API日志查看详细进度")
        
    except requests.exceptions.ConnectionError:
        print("\n✗ 无法连接到API服务器")
        print("  请确保API正在运行:")
        print("    export $(cat .env | grep -v '^#' | xargs)")
        print("    python -m uvicorn api.main:app --host 0.0.0.0 --port 8000")
        
    except Exception as e:
        print(f"\n✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_new_store_prediction()
