#!/usr/bin/env python3
"""
测试前端到后端的数据映射

验证所有字段的正确转换
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from task2_newstore_prediction.utils.converter import convert_frontend_to_backend, validate_frontend_data


def test_all_mappings():
    """测试所有映射关系"""
    print("=" * 60)
    print("测试前端到后端数据映射")
    print("=" * 60)
    
    # 测试用例1: 完整的前端数据（所有字段）
    test_cases = [
        {
            "name": "Station Front + Building + Yes/Yes",
            "data": {
                "latitude": 35.6762,
                "longitude": 139.6503,
                "characteristics": {
                    "population": 50000,
                    "storeLocation": "Station Front",
                    "storeType": "Building",
                    "complexFacilities": "Yes",
                    "parkingAvailable": "Yes",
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
            },
            "expected": {
                "store_location": "駅前",
                "store_type": "ビルイン",
                "complex_facilities": "Yes",
                "parking": "Yes"
            }
        },
        {
            "name": "Residential + Roadside + No/No",
            "data": {
                "latitude": 35.5,
                "longitude": 139.5,
                "characteristics": {
                    "population": 30000,
                    "storeLocation": "Residential",
                    "storeType": "Roadside",
                    "complexFacilities": "No",
                    "parkingAvailable": "No",
                    "storefrontArea": 100.0,
                    "rent": 300000
                },
                "poiCounts": {
                    "office": 50,
                    "industrialLogistics": 10,
                    "educationCulture": 30,
                    "tourism": 20,
                    "retailDining": 80
                }
            },
            "expected": {
                "store_location": "住宅",
                "store_type": "ロードサイド",
                "complex_facilities": "No",
                "parking": "No"
            }
        },
        {
            "name": "Commercial + Building",
            "data": {
                "latitude": 35.7,
                "longitude": 139.7,
                "characteristics": {
                    "population": 80000,
                    "storeLocation": "Commercial",
                    "storeType": "Building",
                    "complexFacilities": "Yes",
                    "parkingAvailable": "No",
                    "storefrontArea": 200.0,
                    "rent": 800000
                },
                "poiCounts": {
                    "office": 200,
                    "industrialLogistics": 30,
                    "educationCulture": 60,
                    "tourism": 40,
                    "retailDining": 250
                }
            },
            "expected": {
                "store_location": "商店街",
                "store_type": "ビルイン",
                "complex_facilities": "Yes",
                "parking": "No"
            }
        },
        {
            "name": "Suburban + Roadside",
            "data": {
                "latitude": 35.4,
                "longitude": 139.4,
                "characteristics": {
                    "population": 20000,
                    "storeLocation": "Suburban",
                    "storeType": "Roadside",
                    "complexFacilities": "No",
                    "parkingAvailable": "Yes",
                    "storefrontArea": 180.0,
                    "rent": 250000
                },
                "poiCounts": {
                    "office": 30,
                    "industrialLogistics": 50,
                    "educationCulture": 20,
                    "tourism": 10,
                    "retailDining": 60
                }
            },
            "expected": {
                "store_location": "郊外",
                "store_type": "ロードサイド",
                "complex_facilities": "No",
                "parking": "Yes"
            }
        }
    ]
    
    all_passed = True
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test_case['name']}")
        print("-" * 60)
        
        # 验证数据格式
        is_valid, error_msg = validate_frontend_data(test_case['data'])
        if not is_valid:
            print(f"✗ 数据验证失败: {error_msg}")
            all_passed = False
            continue
        
        # 转换数据
        backend_data = convert_frontend_to_backend(test_case['data'])
        
        # 验证转换结果
        passed = True
        for key, expected_value in test_case['expected'].items():
            actual_value = backend_data.get(key)
            if actual_value != expected_value:
                print(f"✗ {key}: 期望 '{expected_value}', 实际 '{actual_value}'")
                passed = False
                all_passed = False
            else:
                print(f"✓ {key}: '{actual_value}'")
        
        # 显示完整的后端数据
        if passed:
            print(f"\n✓ 测试通过")
            print(f"后端数据:")
            print(f"  - 位置: ({backend_data['lat']}, {backend_data['lon']})")
            print(f"  - 人口: {backend_data['population']}")
            print(f"  - 店铺位置: {backend_data['store_location']}")
            print(f"  - 店铺类型: {backend_data['store_type']}")
            print(f"  - 综合设施: {backend_data['complex_facilities']}")
            print(f"  - 停车场: {backend_data['parking']}")
            print(f"  - 店面面积: {backend_data['storefront_area']}")
            print(f"  - 租金: {backend_data['rent']}")
            print(f"  - POI统计: {backend_data['poi_counts']}")
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ 所有测试通过！")
    else:
        print("✗ 部分测试失败")
    print("=" * 60)
    
    return all_passed


if __name__ == "__main__":
    success = test_all_mappings()
    exit(0 if success else 1)
