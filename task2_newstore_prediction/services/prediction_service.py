import os
import asyncio
import copy
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
import numpy as np

from api.logger import log_info, log_warning, log_error, log_success

from ..models.store import PredictionResult
from .satellite_service import SatelliteImageService
from .clip_service import CLIPEmbeddingService
from .faiss_service import FAISSVectorService
from .llm_service import LLMPredictionService
from .prediction_components import (
    aggregate_llm_predictions,
    compose_weighted_query_vector,
    encode_location_type_onehot,
    extract_poi_features,
    extract_store_attributes,
    parse_llm_output,
    save_prediction_result,
)


# 创建线程池用于CPU密集型任务
_executor = ThreadPoolExecutor(max_workers=4)


class NewStorePredictionService:
    """新店铺预测服务"""

    def __init__(
        self,
        mapbox_token: str,
        openai_api_key: str,
        openai_base_url: str,
        openai_model: str,
        faiss_index_path: str = "vector_db/faiss_index.faiss",
        metadata_path: str = "vector_db/store_metadata.csv"
    ):
        """初始化所有服务"""
        self.satellite_service = SatelliteImageService(mapbox_token)
        self.clip_service = CLIPEmbeddingService()
        self.faiss_service = FAISSVectorService(faiss_index_path, metadata_path)
        self.llm_service = LLMPredictionService(openai_api_key, openai_base_url, openai_model)
        # 查询向量分段加权（无需重建索引即可生效）
        self.image_weight = float(os.getenv("TASK2_QUERY_IMAGE_WEIGHT", "0.75"))
        self.poi_weight = float(os.getenv("TASK2_QUERY_POI_WEIGHT", "1.35"))
        self.attr_weight = float(os.getenv("TASK2_QUERY_ATTR_WEIGHT", "1.25"))
        self._prediction_metrics_lock = threading.Lock()
        self._last_prediction_metrics: Optional[Dict] = None

    def _ensure_prediction_metrics_state(self) -> None:
        if not hasattr(self, "_prediction_metrics_lock"):
            self._prediction_metrics_lock = threading.Lock()
        if not hasattr(self, "_last_prediction_metrics"):
            self._last_prediction_metrics = None

    def _record_prediction_metrics(self, payload: Dict) -> None:
        self._ensure_prediction_metrics_state()
        with self._prediction_metrics_lock:
            self._last_prediction_metrics = copy.deepcopy(payload)

    def get_last_prediction_metrics(self) -> Optional[Dict]:
        self._ensure_prediction_metrics_state()
        with self._prediction_metrics_lock:
            if self._last_prediction_metrics is None:
                return None
            return copy.deepcopy(self._last_prediction_metrics)

    def generate_store_id(self) -> str:
        """生成新店铺ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"NS_{timestamp}"

    def extract_poi_features(self, poi_counts: dict) -> List[float]:
        """兼容入口：提取POI特征（10维）。"""
        return extract_poi_features(poi_counts)

    def extract_store_attributes(self, characteristics: dict) -> List[float]:
        """兼容入口：提取店铺属性特征（9维）。"""
        return extract_store_attributes(characteristics)

    def _encode_location_type_onehot(self, location: str) -> List[float]:
        """兼容入口：One-Hot编码位置类型（5维）。"""
        return encode_location_type_onehot(location)

    def _log_prediction_start(self) -> None:
        log_info("=" * 70)
        log_info("开始新店铺预测流程")
        log_info("=" * 70)

    @staticmethod
    def _remaining_seconds(deadline_monotonic: Optional[float]) -> Optional[float]:
        if deadline_monotonic is None:
            return None
        return deadline_monotonic - time.monotonic()

    def _ensure_deadline(self, deadline_monotonic: Optional[float], stage_name: str) -> None:
        remaining = self._remaining_seconds(deadline_monotonic)
        if remaining is not None and remaining <= 0:
            raise TimeoutError(f"预测超时：阶段[{stage_name}]已无剩余预算")

    async def _run_executor_with_deadline(
        self,
        loop: asyncio.AbstractEventLoop,
        func,
        *args,
        deadline_monotonic: Optional[float],
        stage_name: str,
    ):
        self._ensure_deadline(deadline_monotonic, stage_name)
        future = loop.run_in_executor(_executor, func, *args)
        remaining = self._remaining_seconds(deadline_monotonic)
        if remaining is None:
            return await future
        try:
            return await asyncio.wait_for(future, timeout=max(0.001, remaining))
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"阶段[{stage_name}]超时（>{remaining:.2f}s）") from exc

    def _generate_new_store_id(self) -> str:
        log_info("[1/7] 生成新店铺ID...")
        store_id = self.generate_store_id()
        log_success(f"  ✓ 店铺ID: {store_id}")
        return store_id

    async def _download_satellite_image(
        self,
        loop: asyncio.AbstractEventLoop,
        request_data: dict,
        store_id: str,
        *,
        deadline_monotonic: Optional[float] = None,
    ) -> str:
        # 2. 下载卫星图（IO密集型，在线程池中执行）
        log_info("[2/7] 下载卫星图像...")
        log_info(f"  位置: ({request_data['lat']:.4f}, {request_data['lon']:.4f})")
        log_info("  配置: zoom=16, size=1280x1280, style=satellite-streets-v12")
        satellite_image_path = await self._run_executor_with_deadline(
            loop,
            self.satellite_service.download_satellite_image,
            request_data["lat"],
            request_data["lon"],
            store_id,
            deadline_monotonic=deadline_monotonic,
            stage_name="download_satellite",
        )
        log_success(f"  ✓ 卫星图已保存: {satellite_image_path}")
        return satellite_image_path

    async def _generate_image_embedding(
        self,
        loop: asyncio.AbstractEventLoop,
        satellite_image_path: str,
        *,
        deadline_monotonic: Optional[float] = None,
    ):
        # 3. 生成图像embedding（CPU密集型，在线程池中执行）
        log_info("[3/7] 使用CLIP模型生成图像embedding...")
        log_info("  模型: openai/clip-vit-base-patch32")
        try:
            image_embedding = await self._run_executor_with_deadline(
                loop,
                self.clip_service.get_image_embedding,
                satellite_image_path,
                deadline_monotonic=deadline_monotonic,
                stage_name="image_embedding",
            )
            log_success("  ✓ 生成512维图像向量")
            return image_embedding
        except Exception as exc:
            policy = os.getenv("TASK2_IMAGE_EMBED_FALLBACK_POLICY", "zero").strip().lower()
            if policy in {"zero", "zeros"}:
                log_warning(f"  ⚠ 图像embedding失败，降级为零向量继续: {exc}")
                return np.zeros(512, dtype=np.float32)
            raise

    def _extract_query_features(self, request_data: dict) -> Tuple[List[float], List[float]]:
        # 4. 提取POI特征和店铺属性（轻量级，直接执行）
        log_info("[4/7] 提取店铺特征...")
        poi_features = self.extract_poi_features(request_data.get("poi_counts", {}))
        store_attributes = self.extract_store_attributes(request_data)
        log_success("  ✓ POI特征: 10维")
        log_success("  ✓ 店铺属性: 9维 (4维属性 + 5维位置One-Hot)")
        return poi_features, store_attributes

    def _build_query_vector(
        self,
        image_embedding,
        poi_features: List[float],
        store_attributes: List[float],
    ):
        # 5. 构建完整向量 (531维)
        log_info("[5/7] 构建完整特征向量...")
        full_vector = compose_weighted_query_vector(
            image_embedding=image_embedding,
            poi_features=poi_features,
            store_attributes=store_attributes,
            image_weight=self.image_weight,
            poi_weight=self.poi_weight,
            attr_weight=self.attr_weight,
        )
        log_success(f"  ✓ 完整向量: {len(full_vector)}维 (512+10+9)")
        log_info(
            f"  查询权重: image={self.image_weight}, poi={self.poi_weight}, attr={self.attr_weight}"
        )
        return full_vector

    async def _search_similar_stores(
        self,
        loop: asyncio.AbstractEventLoop,
        full_vector,
        request_data: dict,
        *,
        deadline_monotonic: Optional[float] = None,
    ):
        # 6. FAISS搜索相似店铺（CPU密集型，在线程池中执行）
        log_info("[6/7] FAISS向量搜索相似店铺...")
        store_location = request_data.get("store_location")
        log_info(f"  筛选条件: store_location={store_location}")
        log_info("  搜索Top 5相似店铺...")
        similar_stores = await self._run_executor_with_deadline(
            loop,
            self.faiss_service.search_similar_stores,
            full_vector,
            store_location,
            5,
            request_data,
            deadline_monotonic=deadline_monotonic,
            stage_name="faiss_search",
        )
        if not similar_stores:
            raise ValueError("未找到可用的相似店铺，无法完成预测")
        log_success(f"  ✓ 找到{len(similar_stores)}个相似店铺:")
        for i, store in enumerate(similar_stores, 1):
            log_info(
                f"    [{i}] {store.store_name} (相似度: {store.similarity_score:.3f}, 销售额: ¥{store.avg_sales:,.0f})"
            )
        return similar_stores

    async def _predict_with_llm(
        self,
        loop: asyncio.AbstractEventLoop,
        satellite_image_path: str,
        request_data: dict,
        similar_stores: List,
        *,
        deadline_monotonic: Optional[float] = None,
    ) -> Dict:
        # 7. LLM预测（IO密集型，在线程池中执行）
        log_info("[7/7] LLM预测销售额...")
        log_info(f"  模型: {self.llm_service.model}")
        log_info(
            f"  策略: 并发调用，逐个预测Top5相似店铺 (parallelism={self.llm_service.parallelism})"
        )
        return await self._run_executor_with_deadline(
            loop,
            self.llm_service.predict_sales,
            satellite_image_path,
            request_data,
            similar_stores,
            deadline_monotonic,
            deadline_monotonic=deadline_monotonic,
            stage_name="llm_predict",
        )

    def _log_llm_outputs(self, llm_predictions: List[Dict]) -> None:
        log_info("[8/8] 解析LLM预测结果...")
        for i, pred in enumerate(llm_predictions):
            log_info(f"  [{i+1}] {pred['reference_store']} - LLM原始返回:")
            log_info(f"      {pred['prediction_text'][:500]}...")

    @staticmethod
    def _log_summary_metrics(summary) -> None:
        if summary.parsed_predictions:
            log_info("计算Top-K累积平均预测...")
            log_success(f"  ✓ Top1预测: ¥{summary.top1_prediction:,.0f}")
            log_success(f"  ✓ Top2平均: ¥{summary.top2_avg:,.0f}")
            log_success(f"  ✓ Top3平均: ¥{summary.top3_avg:,.0f}")
            log_success(f"  ✓ Top4平均: ¥{summary.top4_avg:,.0f}")
            log_success(f"  ✓ Top5平均: ¥{summary.top5_avg:,.0f}")
            return

        log_warning("  ⚠ LLM预测失败，使用相似店铺平均值作为基准")
        log_success(f"  ✓ Top1预测: ¥{summary.top1_prediction:,.0f}")
        log_success(f"  ✓ Top2平均: ¥{summary.top2_avg:,.0f}")
        log_success(f"  ✓ Top3平均: ¥{summary.top3_avg:,.0f}")
        log_success(f"  ✓ Top4平均: ¥{summary.top4_avg:,.0f}")
        log_success(f"  ✓ Top5平均: ¥{summary.top5_avg:,.0f}")

    def _build_prediction_result(self, store_id: str, similar_stores: List, summary) -> PredictionResult:
        log_info("=" * 70)
        log_success(f"预测完成！新店铺ID: {store_id}")
        log_info("=" * 70)
        return PredictionResult(
            new_store_id=store_id,
            top1_prediction=summary.top1_prediction,
            top2_avg=summary.top2_avg,
            top3_avg=summary.top3_avg,
            top4_avg=summary.top4_avg,
            top5_avg=summary.top5_avg,
            similar_stores=similar_stores,
            reasoning=summary.combined_reasoning,
        )

    def _summarize_llm_predictions(self, similar_stores: List, llm_predictions: List[Dict]):
        self._log_llm_outputs(llm_predictions)
        summary = aggregate_llm_predictions(
            similar_stores=similar_stores,
            llm_predictions=llm_predictions,
        )
        for pred in summary.parsed_predictions:
            log_success(
                f"  ✓ [Rank {pred['rank']}] {pred['reference_store']}: "
                f"预测销售额 ¥{pred['predicted_sales']:,.0f}"
            )
        self._log_summary_metrics(summary)
        return summary

    async def predict(
        self,
        request_data: dict,
        deadline_monotonic: Optional[float] = None,
    ) -> PredictionResult:
        """
        完整的预测流程（异步优化版本）

        Args:
            request_data: 前端请求数据（已转换格式）

        Returns:
            预测结果
        """
        loop = asyncio.get_event_loop()
        self._log_prediction_start()

        start_ts = time.time()
        started_at = datetime.fromtimestamp(start_ts).isoformat()
        total_start = time.perf_counter()
        stage_ms: Dict[str, int] = {}
        current_stage = "generate_store_id"
        store_id = ""

        try:
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            store_id = self._generate_new_store_id()
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "download_satellite"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            satellite_image_path = await self._download_satellite_image(
                loop,
                request_data,
                store_id,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "image_embedding"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            image_embedding = await self._generate_image_embedding(
                loop,
                satellite_image_path,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "extract_features"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            poi_features, store_attributes = self._extract_query_features(request_data)
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "build_query_vector"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            full_vector = self._build_query_vector(image_embedding, poi_features, store_attributes)
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "faiss_search"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            similar_stores = await self._search_similar_stores(
                loop,
                full_vector,
                request_data,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "llm_predict"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            llm_result = await self._predict_with_llm(
                loop,
                satellite_image_path,
                request_data,
                similar_stores,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "postprocess_and_save"
            t0 = time.perf_counter()
            self._ensure_deadline(deadline_monotonic, current_stage)
            llm_predictions = llm_result.get("predictions", [])
            summary = self._summarize_llm_predictions(similar_stores, llm_predictions)
            result = self._build_prediction_result(store_id, similar_stores, summary)
            self._save_prediction_result(result, request_data, satellite_image_path)
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            finished_at = datetime.now().isoformat()
            total_ms = int((time.perf_counter() - total_start) * 1000)
            self._record_prediction_metrics(
                {
                    "status": "succeeded",
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "total_ms": total_ms,
                    "stage_ms": stage_ms,
                    "new_store_id": store_id,
                    "similar_store_count": len(similar_stores),
                    "llm_prediction_count": len(llm_predictions),
                    "parsed_prediction_count": len(summary.parsed_predictions),
                }
            )
            return result
        except Exception as exc:
            finished_at = datetime.now().isoformat()
            total_ms = int((time.perf_counter() - total_start) * 1000)
            self._record_prediction_metrics(
                {
                    "status": "failed",
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "total_ms": total_ms,
                    "stage_ms": stage_ms,
                    "failed_stage": current_stage,
                    "error": str(exc),
                    "new_store_id": store_id or None,
                }
            )
            raise

    def _parse_llm_output(self, llm_text: str) -> dict:
        """兼容入口：解析LLM输出。"""
        result = parse_llm_output(llm_text)
        if not result:
            log_error(f"解析LLM输出失败，原始输出: {llm_text[:500]}")
        return result

    def _save_prediction_result(self, result: PredictionResult, request_data: dict, satellite_image_path: str):
        """
        保存预测结果到JSON文件
        
        Args:
            result: 预测结果对象
            request_data: 转换后的请求数据（扁平化格式）
            satellite_image_path: 卫星图路径
        """
        try:
            output_file = save_prediction_result(
                result=result,
                request_data=request_data,
                satellite_image_path=satellite_image_path,
                results_dir=Path("results/task2_predictions"),
            )
            log_success(f"预测结果已保存: {output_file}")
        except Exception as e:
            log_error(f"保存预测结果失败: {e}")
            import traceback
            traceback.print_exc()
            # 不抛出异常，避免影响主流程
