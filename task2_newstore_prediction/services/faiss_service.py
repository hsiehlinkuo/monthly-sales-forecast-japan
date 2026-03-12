import faiss
import numpy as np
import pandas as pd
from pathlib import Path
from typing import List, Tuple
from ..models.store import SimilarStore


class FAISSVectorService:
    """FAISS向量检索服务"""

    def __init__(self, index_path: str = "vector_db/faiss_index.faiss",
                 metadata_path: str = "vector_db/store_metadata.csv"):
        """
        初始化FAISS索引

        Args:
            index_path: FAISS索引文件路径
            metadata_path: 店铺元数据CSV路径
        """
        self.index_path = Path(index_path)
        self.metadata_path = Path(metadata_path)
        self.index = None
        self.metadata = None

        if self.index_path.exists():
            self.load_index()

    def load_index(self):
        """加载FAISS索引和元数据"""
        self.index = faiss.read_index(str(self.index_path))
        self.metadata = pd.read_csv(self.metadata_path)

    def build_index(self, vectors: np.ndarray, metadata: pd.DataFrame):
        """
        构建FAISS索引

        Args:
            vectors: shape为(n, 527)的向量矩阵
            metadata: 店铺元数据DataFrame
        """
        dimension = vectors.shape[1]

        # 归一化向量（用于余弦相似度）
        # CLIP embedding已经归一化，但POI和属性特征没有，所以需要对整个向量归一化
        print(f"归一化向量（用于余弦相似度）...")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        # 避免除以0
        norms = np.where(norms == 0, 1, norms)
        normalized_vectors = vectors / norms
        print(f"✓ 向量已归一化")

        # 使用内积索引（对于归一化向量，内积等于余弦相似度）
        self.index = faiss.IndexFlatIP(dimension)  # IP = Inner Product
        self.index.add(normalized_vectors.astype('float32'))

        # 保存索引和元数据
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))

        self.metadata = metadata
        metadata.to_csv(self.metadata_path, index=False)

    def search_similar_stores(self, query_vector: np.ndarray, store_location: str = None, k: int = 5) -> List[SimilarStore]:
        """
        搜索相似店铺

        流程:
        1. 先根据店舗立地筛选候选店铺（相同位置类型）
        2. 在候选店铺中用FAISS找Top-K最相似的

        Args:
            query_vector: 查询向量 (527维)
            store_location: 店舗立地（位置类型），如"駅前"、"商店街"、"郊外"等
            k: 返回Top-K个相似店铺

        Returns:
            相似店铺列表
        """
        if self.index is None:
            raise ValueError("FAISS索引未加载，请先调用load_index()或build_index()")

        # 1. 根据店舗立地筛选候选店铺
        print(f"    → 筛选候选店铺...")
        if store_location and 'store_location' in self.metadata.columns:
            # 筛选出相同位置类型的店铺
            candidate_mask = self.metadata['store_location'] == store_location
            candidate_indices = self.metadata[candidate_mask].index.tolist()

            if len(candidate_indices) == 0:
                print(f"    ⚠ 没有找到店舗立地为'{store_location}'的候选店铺，使用全部店铺")
                candidate_indices = list(range(len(self.metadata)))
            else:
                print(f"    → 找到 {len(candidate_indices)} 个候选店铺（店舗立地: {store_location}）")
        else:
            # 如果没有指定位置类型，使用全部店铺
            candidate_indices = list(range(len(self.metadata)))
            print(f"    → 未指定店舗立地，使用全部 {len(candidate_indices)} 个店铺作为候选")

        # 2. 归一化查询向量（用于余弦相似度）
        print(f"    → 归一化查询向量...")
        query_norm = np.linalg.norm(query_vector)
        if query_norm == 0:
            query_norm = 1
        normalized_query = query_vector / query_norm
        normalized_query = normalized_query.reshape(1, -1).astype('float32')

        # 3. 在候选店铺中搜索Top-K
        print(f"    → 执行FAISS向量搜索（余弦相似度）...")
        
        # 搜索更多结果以确保有足够的候选
        search_k = min(len(candidate_indices), max(k * 2, 50))
        similarities, indices = self.index.search(normalized_query, search_k)
        print(f"    → FAISS返回 {len(indices[0])} 个结果")
        
        # 调试：打印前几个相似度值
        print(f"    → 前5个余弦相似度: {similarities[0][:5]}")

        # 4. 过滤出候选店铺中的结果
        print(f"    → 过滤并构建相似店铺列表...")
        similar_stores = []
        
        for similarity, idx in zip(similarities[0], indices[0]):
            if idx in candidate_indices:
                store_info = self.metadata.iloc[idx]

                # 余弦相似度范围是[-1, 1]，但对于归一化向量通常是[0, 1]
                # 直接使用余弦相似度作为相似度分数
                similarity_score = float(max(0.0, similarity))  # 确保非负
                
                # 从metadata读取完整特征（用于LLM prompt）
                similar_store = SimilarStore(
                    store_id=str(store_info['store_id']),
                    store_name=store_info['store_name'],
                    similarity_score=similarity_score,
                    avg_sales=float(store_info['avg_sales']),
                    satellite_image_path=store_info['satellite_image_path'],
                    # 详细特征
                    population=int(store_info.get('population', 0)),
                    store_location=str(store_info.get('store_location', 'unknown')),
                    store_type=str(store_info.get('store_type', 'unknown')),
                    complex_facilities=str(store_info.get('complex_facilities', 'No')),
                    parking=str(store_info.get('parking', 'No')),
                    storefront_area=float(store_info.get('storefront_area', 0)),
                    rent=float(store_info.get('rent', 0)),
                    poi_office=int(store_info.get('poi_office', 0)),
                    poi_industrial=int(store_info.get('poi_industrial', 0)),
                    poi_education=int(store_info.get('poi_education', 0)),
                    poi_retail=int(store_info.get('poi_retail', 0)),
                    poi_tourism=int(store_info.get('poi_tourism', 0))
                )
                similar_stores.append(similar_store)
                
                # 调试：打印相似度
                if len(similar_stores) <= 3:
                    print(f"    → 店铺 {store_info['store_name']}: 余弦相似度={similarity:.3f}")

                # 达到k个就停止
                if len(similar_stores) >= k:
                    break

        # 5. 如果候选店铺不足k个，补充其他店铺
        if len(similar_stores) < k:
            print(f"    ⚠ 候选店铺中只找到 {len(similar_stores)} 个相似店铺，少于要求的 {k} 个")
            # 可以选择补充其他位置类型的店铺，或者就返回现有的

        return similar_stores
