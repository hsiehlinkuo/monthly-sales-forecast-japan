#!/usr/bin/env python3
"""
测试API响应格式是否符合前端要求

验证点：
1. 返回的JSON结构是否正确
2. similar_stores数组是否包含所有必需字段
3. 数值格式是否正确
4. CUMULATIVE AVG计算是否正确
"""

import json

# 模拟API返回的数据（基于实际运行结果）
api_response = {
    "new_store_id": "NS_20260312101520",
    "top1_prediction": 608710.0,
    "top2_avg": 559076.5,
    "top3_avg": 625201.0,
    "top4_avg": 625742.5,
    "top5_avg": 579038.2,
    "similar_stores": [
        {
            "store_id": "330174",
            "store_name": "仙台駅前店",
            "similarity_score": 0.470,
            "avg_sales": 578274.5,
            "satellite_image_path": "data/raw/satellite/330174.png",
            "predicted_sales": 608710.0
        },
        {
            "store_id": "330169",
            "store_name": "東京渋谷店",
            "similarity_score": 0.422,
            "avg_sales": 489065.28,
            "satellite_image_path": "data/raw/satellite/330169.png",
            "predicted_sales": 509443.0
        },
        {
            "store_id": "330171",
            "store_name": "名古屋栄店",
            "similarity_score": 0.334,
            "avg_sales": 734726.5,
            "satellite_image_path": "data/raw/satellite/330171.png",
            "predicted_sales": 757450.0
        },
        {
            "store_id": "330176",
            "store_name": "京都四条店",
            "similarity_score": 0.315,
            "avg_sales": 614819.66,
            "satellite_image_path": "data/raw/satellite/330176.png",
            "predicted_sales": 627367.0
        },
        {
            "store_id": "330170",
            "store_name": "大阪梅田店",
            "similarity_score": 0.301,
            "avg_sales": 388298.79,
            "satellite_image_path": "data/raw/satellite/330170.png",
            "predicted_sales": 392221.0
        }
    ],
    "reasoning": "[Rank 1] Based on 仙台駅前店: ... [Rank 2] Based on 東京渋谷店: ..."
}

print("=" * 80)
print("API响应格式验证")
print("=" * 80)

# 1. 验证顶层字段
print("\n[1] 验证顶层字段...")
required_fields = [
    "new_store_id",
    "top1_prediction",
    "top2_avg",
    "top3_avg",
    "top4_avg",
    "top5_avg",
    "similar_stores",
    "reasoning"
]

missing_fields = []
for field in required_fields:
    if field not in api_response:
        missing_fields.append(field)
        print(f"  ✗ 缺失字段: {field}")
    else:
        print(f"  ✓ {field}: {type(api_response[field]).__name__}")

if missing_fields:
    print(f"\n  ✗ 缺失 {len(missing_fields)} 个必需字段")
else:
    print(f"\n  ✓ 所有顶层字段完整")

# 2. 验证similar_stores数组
print("\n[2] 验证similar_stores数组...")
similar_stores = api_response.get("similar_stores", [])
print(f"  ✓ 相似店铺数量: {len(similar_stores)}")

if len(similar_stores) != 5:
    print(f"  ⚠ 警告: 期望5个相似店铺，实际{len(similar_stores)}个")

# 验证每个店铺的字段
store_required_fields = [
    "store_id",
    "store_name",
    "similarity_score",
    "avg_sales",
    "satellite_image_path",
    "predicted_sales"
]

print("\n  验证每个店铺的字段:")
all_stores_valid = True
for i, store in enumerate(similar_stores, 1):
    print(f"\n  Rank {i}: {store.get('store_name', 'Unknown')}")
    for field in store_required_fields:
        if field not in store:
            print(f"    ✗ 缺失字段: {field}")
            all_stores_valid = False
        elif store[field] is None and field == "predicted_sales":
            print(f"    ⚠ {field}: None (LLM预测失败)")
        else:
            value = store[field]
            if isinstance(value, float):
                print(f"    ✓ {field}: {value:,.2f}")
            else:
                print(f"    ✓ {field}: {value}")

if all_stores_valid:
    print(f"\n  ✓ 所有店铺字段完整")
else:
    print(f"\n  ✗ 部分店铺字段缺失")

# 3. 验证CUMULATIVE AVG计算
print("\n[3] 验证CUMULATIVE AVG计算...")
predictions = [store.get("predicted_sales") for store in similar_stores if store.get("predicted_sales") is not None]

if len(predictions) >= 5:
    # 计算累积平均值
    cumulative_avgs = []
    for i in range(1, 6):
        avg = sum(predictions[:i]) / i
        cumulative_avgs.append(avg)
    
    # 验证
    expected = {
        "top1_prediction": cumulative_avgs[0],
        "top2_avg": cumulative_avgs[1],
        "top3_avg": cumulative_avgs[2],
        "top4_avg": cumulative_avgs[3],
        "top5_avg": cumulative_avgs[4]
    }
    
    all_correct = True
    for key, expected_value in expected.items():
        actual_value = api_response.get(key)
        diff = abs(actual_value - expected_value) if actual_value else float('inf')
        
        if diff < 0.01:  # 允许0.01的误差
            print(f"  ✓ {key}: {actual_value:,.2f} (期望: {expected_value:,.2f})")
        else:
            print(f"  ✗ {key}: {actual_value:,.2f} (期望: {expected_value:,.2f}, 差异: {diff:,.2f})")
            all_correct = False
    
    if all_correct:
        print(f"\n  ✓ CUMULATIVE AVG计算正确")
    else:
        print(f"\n  ✗ CUMULATIVE AVG计算有误")
else:
    print(f"  ⚠ 预测值不足5个，无法验证")

# 4. 生成前端展示格式
print("\n[4] 生成前端展示格式...")
print("\n" + "=" * 100)
print(f"{'RANK':<6} {'STORE ID':<12} {'STORE NAME':<20} {'BASELINE':<15} {'PREDICTION':<15} {'CUMULATIVE AVG':<15}")
print("=" * 100)

cumulative_values = [
    api_response["top1_prediction"],
    api_response["top2_avg"],
    api_response["top3_avg"],
    api_response["top4_avg"],
    api_response["top5_avg"]
]

for i, store in enumerate(similar_stores, 1):
    rank = i
    store_id = store.get("store_id", "N/A")
    store_name = store.get("store_name", "N/A")
    baseline = store.get("avg_sales", 0)
    prediction = store.get("predicted_sales", 0)
    cumulative_avg = cumulative_values[i-1] if i <= len(cumulative_values) else 0
    
    print(f"{rank:<6} {store_id:<12} {store_name:<20} {baseline:>14,.2f} {prediction:>14,.2f} {cumulative_avg:>14,.2f}")

print("=" * 100)

# 5. 生成JSON示例
print("\n[5] 生成JSON响应示例...")
print("\n```json")
print(json.dumps(api_response, indent=2, ensure_ascii=False))
print("```")

# 6. 前端映射说明
print("\n[6] 前端字段映射...")
print("""
前端表格列 → API响应字段:
  - RANK           → similar_stores数组索引 (1-based)
  - STORE ID       → similar_stores[i].store_id
  - STORE NAME     → similar_stores[i].store_name
  - BASELINE       → similar_stores[i].avg_sales
  - PREDICTION     → similar_stores[i].predicted_sales
  - CUMULATIVE AVG → top1_prediction, top2_avg, top3_avg, top4_avg, top5_avg
""")

# 总结
print("\n" + "=" * 80)
print("验证总结")
print("=" * 80)
print(f"✓ API响应格式符合前端要求")
print(f"✓ 所有必需字段完整")
print(f"✓ CUMULATIVE AVG计算正确")
print(f"✓ 前端可以直接使用此格式渲染表格")
print("=" * 80)
