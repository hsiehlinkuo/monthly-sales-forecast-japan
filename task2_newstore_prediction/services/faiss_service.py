import faiss
from pathlib import Path
import numpy as np
import pandas as pd
from typing import List, Optional, Dict, Any
from ..models.store import SimilarStore
from .faiss_components import (
    build_similar_store,
    candidate_rows_for_location,
    candidate_store_ids_for_location,
    normalize_store_location,
    normalize_store_type,
    safe_float,
    structured_score,
)
from api.logger import log_info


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

    def _ensure_metadata_loaded(self):
        """确保metadata已加载（候选店铺查询不依赖FAISS index本身）。"""
        if self.metadata is None:
            if not self.metadata_path.exists():
                raise ValueError(f"metadata文件不存在: {self.metadata_path}")
            self.metadata = pd.read_csv(self.metadata_path)

    def _normalize_store_location(self, location: str) -> str:
        # 兼容保留：内部委托至组件函数
        return normalize_store_location(location)

    def build_index(self, vectors: np.ndarray, metadata: pd.DataFrame):
        """
        构建FAISS索引

        Args:
            vectors: shape为(n, 531)的向量矩阵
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

    def _normalize_store_type(self, value: str) -> str:
        # 兼容保留：内部委托至组件函数
        return normalize_store_type(value)

    def _safe_float(self, v, default: float = 0.0) -> float:
        # 兼容保留：内部委托至组件函数
        return safe_float(v, default)

    def _structured_score(self, store_info, query_context: dict) -> float:
        """兼容保留：基于结构化字段的重排分数（0-1）。"""
        return structured_score(store_info, query_context)

    def _ensure_search_ready(self) -> None:
        if self.index is None:
            raise ValueError("FAISS索引未加载，请先调用load_index()或build_index()")
        if self.metadata is None:
            self._ensure_metadata_loaded()

    def _resolve_candidate_store_ids(self, store_location: Optional[str]):
        log_info("    → 筛选候选店铺...")
        candidate_store_ids = candidate_store_ids_for_location(self.metadata, store_location)
        if candidate_store_ids is not None:
            normalized_location = self._normalize_store_location(store_location)
            log_info(
                f"    → 找到 {len(candidate_store_ids)} 个候选店铺（店舗立地: {normalized_location}）"
            )
            return candidate_store_ids

        if store_location and "store_location" in self.metadata.columns:
            normalized_location = self._normalize_store_location(store_location)
            print(f"    ⚠ 没有找到店舗立地为'{normalized_location}'的候选店铺，使用全部店铺")
        else:
            log_info("    → 未指定店舗立地，使用全部店铺作为候选")
        return None

    @staticmethod
    def _normalize_query_vector(query_vector: np.ndarray) -> np.ndarray:
        query_norm = np.linalg.norm(query_vector)
        if query_norm == 0:
            query_norm = 1
        normalized_query = query_vector / query_norm
        return normalized_query.reshape(1, -1).astype("float32")

    def _resolve_search_k(self, candidate_store_ids, k: int) -> int:
        if candidate_store_ids is not None:
            return max(1, len(self.metadata))
        return max(1, k)

    def _collect_similar_stores(
        self,
        similarities,
        indices,
        candidate_store_ids,
        k: int,
        query_context: Optional[dict],
    ) -> List[SimilarStore]:
        log_info("    → 过滤并构建相似店铺列表...")
        similar_stores: List[SimilarStore] = []
        for similarity, idx in zip(similarities[0], indices[0]):
            store_info = self.metadata.iloc[idx]
            store_id_str = str(store_info["store_id"])

            if candidate_store_ids is not None and store_id_str not in candidate_store_ids:
                continue

            similarity_score = float(max(0.0, similarity))
            similar_store = build_similar_store(
                store_info=store_info,
                base_similarity=similarity_score,
                query_context=query_context,
            )
            similar_stores.append(similar_store)

            if len(similar_stores) <= 3:
                log_info(f"    → 店铺 {store_info['store_name']}: 余弦相似度={similarity:.3f}")

            if len(similar_stores) >= max(k, 20):
                break
        return similar_stores

    @staticmethod
    def _sort_and_trim(stores: List[SimilarStore], k: int) -> List[SimilarStore]:
        return sorted(stores, key=lambda s: s.similarity_score, reverse=True)[:k]

    def search_similar_stores(
        self,
        query_vector: np.ndarray,
        store_location: str = None,
        k: int = 5,
        query_context: Optional[dict] = None,
    ) -> List[SimilarStore]:
        """
        搜索相似店铺

        流程:
        1. 先根据店舗立地筛选候选店铺（相同位置类型）
        2. 在候选店铺中用FAISS找Top-K最相似的

        Args:
            query_vector: 查询向量 (531维)
            store_location: 店舗立地（位置类型），如"駅前"、"商店街"、"郊外"等
            k: 返回Top-K个相似店铺

        Returns:
            相似店铺列表
        """
        self._ensure_search_ready()
        candidate_store_ids = self._resolve_candidate_store_ids(store_location)

        log_info("    → 归一化查询向量...")
        normalized_query = self._normalize_query_vector(query_vector)

        log_info("    → 执行FAISS向量搜索（余弦相似度）...")
        search_k = self._resolve_search_k(candidate_store_ids, k)
        similarities, indices = self.index.search(normalized_query, search_k)
        log_info(f"    → FAISS返回 {len(indices[0])} 个结果")
        log_info(f"    → 前5个余弦相似度: {similarities[0][:5]}")

        similar_stores = self._collect_similar_stores(
            similarities=similarities,
            indices=indices,
            candidate_store_ids=candidate_store_ids,
            k=k,
            query_context=query_context,
        )

        if len(similar_stores) < k:
            print(f"    ⚠ 候选店铺中只找到 {len(similar_stores)} 个相似店铺，少于要求的 {k} 个")
        return self._sort_and_trim(similar_stores, k)

    def get_candidate_stores(self, store_location: str, limit: int = 200) -> List[Dict[str, Any]]:
        """
        根据店舗立地返回候选店铺列表（用于前端候选展示/校验）。
        """
        self._ensure_metadata_loaded()
        return candidate_rows_for_location(
            metadata=self.metadata,
            store_location=store_location,
            limit=limit,
        )
