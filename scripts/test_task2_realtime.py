#!/usr/bin/env python3
"""
测试任务2新店铺预测API - 实时显示后台日志
"""

import requests
import json
import time
import sys

# API配置
API_BASE_URL = "http://localhost:8000"

def test_new_store_prediction():
    """测试新店铺预测 - 实时监控"""
    print("=" * 70)
    print("测试任务2：新店铺销量预测（实时监控版）")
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
    print("发送预测请求...")
    print("=" * 70)
    print("\n提示: 请在另一个终端查看API日志，可以看到详细的后台进度")
    print("      API日志会显示每个步骤的详细信息：")
    print("      - [1/7] 生成店铺ID")
    print("      - [2/7] 下载卫星图")
    print("      - [3/7] CLIP生成embedding")
    print("      - [4/7] 提取特征")
    print("      - [5/7] 构建向量")
    print("      - [6/7] FAISS搜索")
    print("      - [7/7] LLM预测（5次串行调用）")
    print("\n")
    
    start_time = time.time()
    
    try:
        print("→ 连接到 API...")
        print("→ 等待响应（预计需要2-5分钟，取决于LLM响应速度）...")
        print()
        
        # 使用更长的超时时间（15分钟）
        response = requests.post(
            f"{API_BASE_URL}/api/v1/newstore/predict",
            json=test_data,
            timeout=900,  # 15分钟超时
            stream=False
        )
        
        elapsed = time.time() - start_time
        print(f"\n✓ 收到响应 (总耗时: {elapsed:.1f}秒 = {elapsed/60:.1f}分钟)")
        
        if response.status_code == 200:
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
                reasoning_lines = result['reasoning'].split('\n\n')
                for line in reasoning_lines[:3]:  # 只显示前3个
                    print(f"  {line[:200]}...")
            
            print("\n" + "=" * 70)
            print("✓ 测试完成")
            print("=" * 70)
            
        else:
            print(f"\n✗ 预测失败")
            print(f"  状态码: {response.status_code}")
            print(f"  错误信息: {response.text[:500]}")
            
    except requests.exceptions.Timeout:
        elapsed = time.time() - start_time
        print(f"\n✗ 请求超时 (已等待 {elapsed:.1f}秒 = {elapsed/60:.1f}分钟)")
        print("\n可能的原因:")
        print("  1. LLM API响应太慢（5个相似店铺需要串行调用5次）")
        print("  2. Mapbox下载卫星图网络问题")
        print("  3. CLIP模型处理时间过长")
        print("\n建议:")
        print("  1. 检查API终端的日志，看卡在哪一步")
        print("  2. 检查网络连接（Mapbox和OpenAI API）")
        print("  3. 如果卡在LLM调用，可能是API速率限制")
        
    except requests.exceptions.ConnectionError:
        print("\n✗ 无法连接到API服务器")
        print("\n请确保API正在运行:")
        print("  export $(cat .env | grep -v '^#' | xargs)")
        print("  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000")
        
    except Exception as e:
        print(f"\n✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_new_store_prediction()
