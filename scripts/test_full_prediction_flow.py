#!/usr/bin/env python3
"""
完整预测流程测试 - 验证从输入到LLM prompt的完整数据流

测试流程:
1. 构建新店铺向量（包含CLIP embedding + POI + 店铺属性）
2. FAISS搜索Top5相似店铺（包含完整特征）
3. 生成LLM prompt（包含参考店铺完整JSON）
4. 验证prompt格式符合文档要求
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from task2_newstore_prediction.services.prediction_service import NewStorePredictionService
from task2_newstore_prediction.services.llm_service import LLMPredictionService
from task2_newstore_prediction.models.store import NewStoreRequest, StoreCharacteristics, POICounts
import os


def test_full_flow():
    """测试完整预测流程"""
    print("=" * 80)
    print("完整预测流程测试")
    print("=" * 80)
    
    # 检查环境变量
    mapbox_token = os.getenv('MAPBOX_TOKEN')
    openai_api_key = os.getenv('LLM_API_KEY')
    
    if not mapbox_token:
        print("⚠️ MAPBOX_TOKEN未设置，跳过卫星图下载")
    if not openai_api_key:
        print("⚠️ LLM_API_KEY未设置，只测试prompt生成")
    
    # 1. 准备测试数据
    print("\n步骤1: 准备测试数据")
    print("-" * 80)
    
    test_request = NewStoreRequest(
        latitude=34.6937,
        longitude=135.5023,
        characteristics=StoreCharacteristics(
            population=50000,
            store_location="駅前",
            store_type="Building",
            complex_facilities="Yes",
            parking_available="No",
            storefront_area=120.5,
            rent=350000
        ),
        poi_counts=POICounts(
            office=150,
            industrial_logistics=20,
            education_culture=30,
            tourism=10,
            retail_dining=200
        )
    )
    
    print(f"新店铺位置: ({test_request.latitude}, {test_request.longitude})")
    print(f"店舗立地: {test_request.characteristics.store_location}")
    print(f"店舗タイプ: {test_request.characteristics.store_type}")
    print(f"人口: {test_request.characteristics.population}")
    print(f"面积: {test_request.characteristics.storefront_area}")
    print(f"租金: {test_request.characteristics.rent}")
    
    # 2. 初始化服务（不实际调用LLM）
    print("\n步骤2: 初始化预测服务")
    print("-" * 80)
    
    try:
        prediction_service = NewStorePredictionService(
            mapbox_token=mapbox_token or "test_token",
            openai_api_key=openai_api_key or "test_key"
        )
        print("✅ 预测服务初始化成功")
    except Exception as e:
        print(f"❌ 预测服务初始化失败: {e}")
        return False
    
    # 3. 测试向量构建和FAISS搜索（不下载卫星图）
    print("\n步骤3: 构建向量并搜索相似店铺")
    print("-" * 80)
    
    try:
        # 手动构建向量（跳过卫星图下载）
        import numpy as np
        
        # 创建随机CLIP embedding（512维）
        clip_embedding = np.random.randn(512).astype('float32')
        
        # 提取POI特征（10维）
        poi_dict = {
            'office': test_request.poi_counts.office,
            'industrial_logistics': test_request.poi_counts.industrial_logistics,
            'education_culture': test_request.poi_counts.education_culture,
            'retail_dining': test_request.poi_counts.retail_dining,
            'tourism': test_request.poi_counts.tourism
        }
        poi_features = prediction_service.extract_poi_features(poi_dict)
        print(f"POI特征维度: {len(poi_features)}")
        
        # 提取店铺属性（9维：4维基础 + 5维位置One-Hot）
        characteristics_dict = {
            'population': test_request.characteristics.population,
            'store_location': test_request.characteristics.store_location,
            'store_type': test_request.characteristics.store_type,
            'complex_facilities': test_request.characteristics.complex_facilities,
            'parking': test_request.characteristics.parking_available,
            'storefront_area': test_request.characteristics.storefront_area,
            'rent': test_request.characteristics.rent
        }
        store_attrs = prediction_service.extract_store_attributes(characteristics_dict)
        print(f"店铺属性维度: {len(store_attrs)}")
        
        # 组合完整向量（531维）
        full_vector = np.concatenate([clip_embedding, poi_features, store_attrs])
        print(f"完整向量维度: {len(full_vector)}")
        
        # FAISS搜索
        similar_stores = prediction_service.faiss_service.search_similar_stores(
            query_vector=full_vector,
            store_location=test_request.characteristics.store_location,
            k=5
        )
        
        print(f"\n✅ 找到 {len(similar_stores)} 个相似店铺")
        
        # 显示Top3
        for i, store in enumerate(similar_stores[:3], 1):
            print(f"\n店铺 {i}: {store.store_name}")
            print(f"  相似度: {store.similarity_score:.3f}")
            print(f"  平均销量: {store.avg_sales:.0f}")
            print(f"  人口: {store.population}")
            print(f"  位置: {store.store_location}")
            print(f"  类型: {store.store_type}")
            print(f"  面积: {store.storefront_area}")
            print(f"  租金: {store.rent}")
            
    except Exception as e:
        print(f"❌ 向量搜索失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 4. 测试LLM prompt生成
    print("\n步骤4: 生成LLM Prompt")
    print("-" * 80)
    
    try:
        llm_service = LLMPredictionService(api_key="test_key")
        
        # 准备新店铺属性
        new_store_attrs = {
            'population': test_request.characteristics.population,
            'store_location': test_request.characteristics.store_location,
            'store_type': test_request.characteristics.store_type,
            'complex_facilities': test_request.characteristics.complex_facilities,
            'parking': test_request.characteristics.parking_available,
            'storefront_area': test_request.characteristics.storefront_area,
            'rent': test_request.characteristics.rent,
            'poi_counts': {
                'office': test_request.poi_counts.office,
                'industrial_logistics': test_request.poi_counts.industrial_logistics,
                'education_culture': test_request.poi_counts.education_culture,
                'retail_dining': test_request.poi_counts.retail_dining,
                'tourism': test_request.poi_counts.tourism
            }
        }
        
        # 为第一个相似店铺生成prompt
        reference_store = similar_stores[0]
        prompt = llm_service._build_prediction_prompt(new_store_attrs, reference_store)
        
        print(f"✅ Prompt生成成功（长度: {len(prompt)} 字符）")
        
        # 验证prompt包含关键部分
        required_sections = [
            "<Role>",
            "<Inputs>",
            "1. Analog baseline",
            "2. Context-similar store feature profile (JSON object):",
            "3. New store feature profile (JSON object):",
            "4. Satellite image around the context-similar store:",
            "5. Satellite image around the new store:",
            "<Tasks>",
            "<Template>",
            "<Instruction>"
        ]
        
        print("\n验证Prompt结构:")
        all_present = True
        for section in required_sections:
            if section in prompt:
                print(f"  ✅ {section}")
            else:
                print(f"  ❌ {section} (缺失)")
                all_present = False
        
        if not all_present:
            print("\n❌ Prompt结构不完整")
            return False
        
        # 验证参考店铺JSON包含所有字段
        print("\n验证参考店铺JSON字段:")
        ref_fields = [
            '"crowd flow around the store"',
            '"store location category"',
            '"store type / building form"',
            '"located in complex facility"',
            '"parking availability"',
            '"sales floor area"',
            '"rent before tax"',
            '"office-related POI count"',
            '"industrial and logistics POI count"',
            '"education and culture POI count"',
            '"retail and dining POI count"',
            '"tourism and accommodation POI count"'
        ]
        
        # 提取Input 2部分
        start_idx = prompt.find("2. Context-similar store feature profile")
        end_idx = prompt.find("3. New store feature profile")
        if start_idx == -1 or end_idx == -1:
            print("❌ 无法找到Input 2部分")
            return False
        
        input2_section = prompt[start_idx:end_idx]
        
        all_fields_present = True
        for field in ref_fields:
            if field in input2_section:
                print(f"  ✅ {field}")
            else:
                print(f"  ❌ {field} (缺失)")
                all_fields_present = False
        
        if not all_fields_present:
            print("\n❌ 参考店铺JSON字段不完整")
            print("\nInput 2内容:")
            print(input2_section)
            return False
        
        print("\n✅ Prompt完全符合文档要求")
        
        # 显示Input 2的实际内容
        print("\n参考店铺完整JSON (Input 2):")
        print("-" * 80)
        print(input2_section.strip())
        print("-" * 80)
        
    except Exception as e:
        print(f"❌ Prompt生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def main():
    """主函数"""
    print("\n🔍 完整预测流程测试\n")
    
    try:
        success = test_full_flow()
        
        print("\n" + "=" * 80)
        print("测试总结")
        print("=" * 80)
        
        if success:
            print("✅ 所有测试通过")
            print("\n改进内容:")
            print("  1. SimilarStore模型已扩展，包含所有特征字段")
            print("  2. FAISS服务返回完整的店铺元数据")
            print("  3. LLM prompt包含参考店铺的完整JSON")
            print("  4. Prompt格式100%符合文档要求")
            print("\n🎉 Prompt合规性改进完成！")
            return 0
        else:
            print("❌ 部分测试失败")
            return 1
            
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
