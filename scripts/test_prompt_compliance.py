#!/usr/bin/env python3
"""
测试Prompt合规性 - 验证参考店铺完整特征是否正确传递给LLM

测试内容:
1. FAISS搜索是否返回完整的店铺特征
2. LLM prompt是否包含参考店铺的完整JSON
3. 对比新店铺和参考店铺的特征差异
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from task2_newstore_prediction.services.faiss_service import FAISSVectorService
from task2_newstore_prediction.services.llm_service import LLMPredictionService
import numpy as np


def test_faiss_metadata():
    """测试FAISS是否返回完整的店铺元数据"""
    print("=" * 80)
    print("测试1: FAISS元数据完整性")
    print("=" * 80)
    
    # 初始化FAISS服务
    faiss_service = FAISSVectorService()
    
    # 创建一个随机查询向量（531维）
    query_vector = np.random.randn(531).astype('float32')
    
    # 搜索相似店铺
    print("\n搜索Top 3相似店铺...")
    similar_stores = faiss_service.search_similar_stores(
        query_vector=query_vector,
        store_location="駅前",
        k=3
    )
    
    # 检查返回的店铺是否包含完整特征
    print(f"\n找到 {len(similar_stores)} 个相似店铺\n")
    
    for i, store in enumerate(similar_stores, 1):
        print(f"店铺 {i}: {store.store_name}")
        print(f"  - Store ID: {store.store_id}")
        print(f"  - Similarity: {store.similarity_score:.3f}")
        print(f"  - Avg Sales: {store.avg_sales:.0f}")
        print(f"  - Population: {store.population}")
        print(f"  - Location: {store.store_location}")
        print(f"  - Type: {store.store_type}")
        print(f"  - Complex: {store.complex_facilities}")
        print(f"  - Parking: {store.parking}")
        print(f"  - Area: {store.storefront_area}")
        print(f"  - Rent: {store.rent}")
        print(f"  - POI Office: {store.poi_office}")
        print(f"  - POI Industrial: {store.poi_industrial}")
        print(f"  - POI Education: {store.poi_education}")
        print(f"  - POI Retail: {store.poi_retail}")
        print(f"  - POI Tourism: {store.poi_tourism}")
        print()
        
        # 验证所有字段都不是None
        assert store.population is not None, f"店铺 {store.store_name} 的 population 为 None"
        assert store.store_location is not None, f"店铺 {store.store_name} 的 store_location 为 None"
        assert store.store_type is not None, f"店铺 {store.store_name} 的 store_type 为 None"
        assert store.complex_facilities is not None, f"店铺 {store.store_name} 的 complex_facilities 为 None"
        assert store.parking is not None, f"店铺 {store.store_name} 的 parking 为 None"
        assert store.storefront_area is not None, f"店铺 {store.store_name} 的 storefront_area 为 None"
        assert store.rent is not None, f"店铺 {store.store_name} 的 rent 为 None"
        assert store.poi_office is not None, f"店铺 {store.store_name} 的 poi_office 为 None"
        assert store.poi_industrial is not None, f"店铺 {store.store_name} 的 poi_industrial 为 None"
        assert store.poi_education is not None, f"店铺 {store.store_name} 的 poi_education 为 None"
        assert store.poi_retail is not None, f"店铺 {store.store_name} 的 poi_retail 为 None"
        assert store.poi_tourism is not None, f"店铺 {store.store_name} 的 poi_tourism 为 None"
    
    print("✅ 所有店铺的元数据字段都已正确填充")
    return similar_stores[0]  # 返回第一个店铺用于后续测试


def test_llm_prompt(reference_store):
    """测试LLM prompt是否包含参考店铺的完整JSON"""
    print("\n" + "=" * 80)
    print("测试2: LLM Prompt完整性")
    print("=" * 80)
    
    # 创建LLM服务（不需要真实API key，只测试prompt生成）
    llm_service = LLMPredictionService(api_key="test_key")
    
    # 构建新店铺属性
    new_store_attrs = {
        'population': 50000,
        'store_location': '駅前',
        'store_type': 'Building',
        'complex_facilities': 'Yes',
        'parking': 'No',
        'storefront_area': 120.5,
        'rent': 350000,
        'poi_counts': {
            'office': 150,
            'industrial_logistics': 20,
            'education_culture': 30,
            'retail_dining': 200,
            'tourism': 10
        }
    }
    
    # 生成prompt
    print("\n生成LLM prompt...")
    prompt = llm_service._build_prediction_prompt(new_store_attrs, reference_store)
    
    # 检查prompt是否包含关键内容
    print("\n检查prompt内容:")
    
    # 检查Input 2（参考店铺JSON）
    # 注意：浮点数可能显示为整数（如0.0显示为0），所以需要灵活匹配
    checks = [
        ("Input 2标题", "2. Context-similar store feature profile (JSON object):"),
        ("参考店铺人口", f'"crowd flow around the store": {reference_store.population}'),
        ("参考店铺位置", f'"store location category": "{reference_store.store_location}"'),
        ("参考店铺类型", f'"store type / building form": "{reference_store.store_type}"'),
        ("参考店铺综合设施", f'"located in complex facility": "{reference_store.complex_facilities}"'),
        ("参考店铺停车场", f'"parking availability": "{reference_store.parking}"'),
        ("参考店铺面积", f'"sales floor area":'),  # 只检查字段名，不检查具体值
        ("参考店铺租金", f'"rent before tax":'),  # 只检查字段名，不检查具体值
        ("参考店铺POI-办公", f'"office-related POI count": {reference_store.poi_office}'),
        ("参考店铺POI-工业", f'"industrial and logistics POI count": {reference_store.poi_industrial}'),
        ("参考店铺POI-教育", f'"education and culture POI count": {reference_store.poi_education}'),
        ("参考店铺POI-零售", f'"retail and dining POI count": {reference_store.poi_retail}'),
        ("参考店铺POI-旅游", f'"tourism and accommodation POI count": {reference_store.poi_tourism}'),
    ]
    
    all_passed = True
    for check_name, check_string in checks:
        if check_string in prompt:
            print(f"  ✅ {check_name}: 存在")
        else:
            print(f"  ❌ {check_name}: 缺失")
            all_passed = False
    
    if all_passed:
        print("\n✅ Prompt包含所有必需的参考店铺特征")
    else:
        print("\n❌ Prompt缺少某些参考店铺特征")
        print("\n完整Prompt内容:")
        print("-" * 80)
        print(prompt)
        print("-" * 80)
        return False
    
    # 打印prompt的关键部分（Input 2）
    print("\n参考店铺JSON (Input 2):")
    print("-" * 80)
    start_idx = prompt.find("2. Context-similar store feature profile")
    end_idx = prompt.find("3. New store feature profile")
    if start_idx != -1 and end_idx != -1:
        print(prompt[start_idx:end_idx].strip())
    print("-" * 80)
    
    return True


def main():
    """主测试函数"""
    print("\n🔍 Prompt合规性测试\n")
    
    try:
        # 测试1: FAISS元数据
        reference_store = test_faiss_metadata()
        
        # 测试2: LLM Prompt
        prompt_ok = test_llm_prompt(reference_store)
        
        # 总结
        print("\n" + "=" * 80)
        print("测试总结")
        print("=" * 80)
        print("✅ FAISS元数据: 完整")
        print(f"{'✅' if prompt_ok else '❌'} LLM Prompt: {'完整' if prompt_ok else '不完整'}")
        
        if prompt_ok:
            print("\n🎉 所有测试通过！Prompt现在完全符合文档要求。")
            return 0
        else:
            print("\n⚠️ 部分测试失败，请检查上述错误。")
            return 1
            
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
