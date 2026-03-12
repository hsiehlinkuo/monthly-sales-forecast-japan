#!/usr/bin/env python3
"""
快速测试相似度计算是否正常
"""

import sys
from pathlib import Path
import numpy as np

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from task2_newstore_prediction.services.faiss_service import FAISSVectorService

def test_similarity():
    """测试FAISS相似度计算"""
    print("=" * 70)
    print("测试FAISS相似度计算")
    print("=" * 70)
    
    # 加载FAISS服务
    print("\n加载FAISS索引...")
    faiss_service = FAISSVectorService()
    
    if faiss_service.index is None:
        print("✗ FAISS索引未加载")
        return
    
    print(f"✓ 索引已加载，包含 {faiss_service.index.ntotal} 个店铺")
    
    # 创建一个测试向量（随机527维向量）
    print("\n创建测试查询向量...")
    test_vector = np.random.randn(527).astype('float32')
    
    # 搜索相似店铺
    print("\n搜索Top 5相似店铺...")
    similar_stores = faiss_service.search_similar_stores(test_vector, store_location=None, k=5)
    
    print(f"\n✓ 找到 {len(similar_stores)} 个相似店铺:")
    print("-" * 70)
    
    for i, store in enumerate(similar_stores, 1):
        print(f"\n[{i}] {store.store_name}")
        print(f"    店铺ID: {store.store_id}")
        print(f"    相似度: {store.similarity_score:.3f}")
        print(f"    历史销售额: ¥{store.avg_sales:,.0f}")
    
    print("\n" + "=" * 70)
    
    # 检查相似度是否正常
    if all(s.similarity_score > 0 for s in similar_stores):
        print("✓ 相似度计算正常！所有相似度都大于0")
    else:
        print("✗ 相似度计算异常！存在相似度为0的店铺")
    
    print("=" * 70)

if __name__ == "__main__":
    test_similarity()
