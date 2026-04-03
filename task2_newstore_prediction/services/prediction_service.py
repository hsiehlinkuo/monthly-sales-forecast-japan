import asyncio
import copy
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from api.logger import log_error, log_info, log_success, log_warning

from ..models.store import PredictionResult
from .faiss_service import FAISSVectorService, SimilarStoreSelectionResult
from .llm_service import LLMPredictionService
from .prediction_components import (
    aggregate_llm_predictions,
    parse_llm_output,
    save_prediction_result,
)
from .satellite_service import SatelliteImageService


_executor = ThreadPoolExecutor(max_workers=4)


class NewStorePredictionService:
    """新店铺预测服务（新流程：Carto + ResNet18/PCA32 + RF proximity）"""

    def __init__(
        self,
        mapbox_token: str,
        openai_api_key: str,
        openai_base_url: str,
        openai_model: str,
        metadata_path: str = "vector_db/store_metadata.csv",
        source_csv_path: Optional[str] = None,
        image_dir: Optional[str] = None,
    ):
        self.satellite_service = SatelliteImageService(mapbox_token)
        self.faiss_service = FAISSVectorService(
            metadata_path=metadata_path,
            source_csv_path=source_csv_path,
            image_dir=image_dir,
        )
        self.llm_service = LLMPredictionService(openai_api_key, openai_base_url, openai_model)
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
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"NS_{timestamp}"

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
        log_info("[1/6] 生成新店铺ID...")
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
        log_info("[2/6] 生成Carto图像...")
        log_info(f"  位置: ({request_data['lat']:.4f}, {request_data['lon']:.4f})")
        log_info("  配置: zoom=16, 3x3 tiles, Carto light_nolabels")
        image_path = await self._run_executor_with_deadline(
            loop,
            self.satellite_service.download_satellite_image,
            request_data["lat"],
            request_data["lon"],
            store_id,
            deadline_monotonic=deadline_monotonic,
            stage_name="download_satellite",
        )
        log_success(f"  ✓ 图像已保存: {image_path}")
        return image_path

    async def _prepare_query_store(
        self,
        loop: asyncio.AbstractEventLoop,
        request_data: dict,
        store_id: str,
        image_path: str,
        *,
        deadline_monotonic: Optional[float] = None,
    ):
        log_info("[3/6] 生成新店图像特征并组装筛店输入...")
        query_store = await self._run_executor_with_deadline(
            loop,
            self.faiss_service.prepare_query_store,
            request_data,
            store_id,
            image_path,
            deadline_monotonic=deadline_monotonic,
            stage_name="image_embedding",
        )
        log_success("  ✓ 已完成ResNet18图像特征提取")
        return query_store

    async def _search_similar_stores(
        self,
        loop: asyncio.AbstractEventLoop,
        query_store,
        request_data: dict,
        *,
        deadline_monotonic: Optional[float] = None,
    ) -> SimilarStoreSelectionResult:
        log_info("[4/6] 执行PCA32 + RandomForest proximity 相似店筛选...")
        selection_result = await self._run_executor_with_deadline(
            loop,
            self.faiss_service.search_similar_stores,
            query_store,
            request_data.get("store_location"),
            5,
            request_data,
            deadline_monotonic=deadline_monotonic,
            stage_name="faiss_search",
        )
        if isinstance(selection_result, list):
            selection_result = SimilarStoreSelectionResult(
                similar_stores=selection_result,
                target_prediction=0.0,
                target_json_path="",
                similar_json_path="",
            )
        if not selection_result.similar_stores:
            raise ValueError("未找到可用的相似店铺，无法完成预测")
        log_success(f"  ✓ 找到{len(selection_result.similar_stores)}个相似店铺:")
        for i, store in enumerate(selection_result.similar_stores, 1):
            log_info(
                f"    [{i}] {store.store_name} (相似度: {store.similarity_score:.3f}, 销售额: ¥{store.avg_sales:,.0f})"
            )
        if selection_result.target_prediction:
            log_info(f"  RF目标店参考预测: ¥{selection_result.target_prediction:,.0f}")
        return selection_result

    async def _predict_with_llm(
        self,
        loop: asyncio.AbstractEventLoop,
        image_path: str,
        request_data: dict,
        similar_stores: List,
        selection_result: SimilarStoreSelectionResult,
        store_id: str,
        *,
        deadline_monotonic: Optional[float] = None,
    ) -> Dict:
        log_info("[5/6] LLM预测销售额...")
        log_info(f"  模型: {self.llm_service.model}")
        log_info(f"  策略: Top5相似店并发预测 (parallelism={self.llm_service.parallelism})")
        llm_request_data = dict(request_data)
        llm_request_data["new_store_id"] = store_id
        llm_request_data["selection_target_prediction"] = selection_result.target_prediction
        return await self._run_executor_with_deadline(
            loop,
            self.llm_service.predict_sales,
            image_path,
            llm_request_data,
            similar_stores,
            deadline_monotonic,
            deadline_monotonic=deadline_monotonic,
            stage_name="llm_predict",
        )

    def _log_llm_outputs(self, llm_predictions: List[Dict]) -> None:
        log_info("[6/6] 解析LLM预测结果...")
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

        log_warning("  ⚠ LLM预测失败，回退到RF参考值")
        log_success(f"  ✓ Top1预测: ¥{summary.top1_prediction:,.0f}")
        log_success(f"  ✓ Top2平均: ¥{summary.top2_avg:,.0f}")
        log_success(f"  ✓ Top3平均: ¥{summary.top3_avg:,.0f}")
        log_success(f"  ✓ Top4平均: ¥{summary.top4_avg:,.0f}")
        log_success(f"  ✓ Top5平均: ¥{summary.top5_avg:,.0f}")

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

    def _build_prediction_result(
        self,
        store_id: str,
        selection_result: SimilarStoreSelectionResult,
        summary,
    ) -> PredictionResult:
        log_info("=" * 70)
        log_success(f"预测完成！新店铺ID: {store_id}")
        log_info("=" * 70)
        return PredictionResult(
            new_store_id=store_id,
            prediction_time=datetime.now().isoformat(),
            top1_prediction=summary.top1_prediction,
            top2_avg=summary.top2_avg,
            top3_avg=summary.top3_avg,
            top4_avg=summary.top4_avg,
            top5_avg=summary.top5_avg,
            similar_stores=selection_result.similar_stores,
            reasoning=summary.combined_reasoning,
            selection_target_prediction=selection_result.target_prediction or None,
            selection_artifacts={
                "target_store_json": selection_result.target_json_path or None,
                "similar_stores_json": selection_result.similar_json_path or None,
            },
        )

    async def predict(
        self,
        request_data: dict,
        deadline_monotonic: Optional[float] = None,
    ) -> PredictionResult:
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
            image_path = await self._download_satellite_image(
                loop,
                request_data,
                store_id,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "image_embedding"
            t0 = time.perf_counter()
            query_store = await self._prepare_query_store(
                loop,
                request_data,
                store_id,
                image_path,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "faiss_search"
            t0 = time.perf_counter()
            selection_result = await self._search_similar_stores(
                loop,
                query_store,
                request_data,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "llm_predict"
            t0 = time.perf_counter()
            llm_result = await self._predict_with_llm(
                loop,
                image_path,
                request_data,
                selection_result.similar_stores,
                selection_result,
                store_id,
                deadline_monotonic=deadline_monotonic,
            )
            stage_ms[current_stage] = int((time.perf_counter() - t0) * 1000)

            current_stage = "postprocess_and_save"
            t0 = time.perf_counter()
            llm_predictions = llm_result.get("predictions", [])
            summary = self._summarize_llm_predictions(selection_result.similar_stores, llm_predictions)
            result = self._build_prediction_result(store_id, selection_result, summary)
            self._save_prediction_result(result, request_data, image_path)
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
                    "similar_store_count": len(selection_result.similar_stores),
                    "llm_prediction_count": len(llm_predictions),
                    "parsed_prediction_count": len(summary.parsed_predictions),
                    "selection_target_prediction": selection_result.target_prediction,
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
        result = parse_llm_output(llm_text)
        if not result:
            log_error(f"解析LLM输出失败，原始输出: {llm_text[:500]}")
        return result

    def _save_prediction_result(self, result: PredictionResult, request_data: dict, image_path: str):
        try:
            output_file = save_prediction_result(
                result=result,
                request_data=request_data,
                satellite_image_path=image_path,
                results_dir=Path("results/task2_predictions"),
            )
            log_success(f"预测结果已保存: {output_file}")
        except Exception as exc:
            log_error(f"保存预测结果失败: {exc}")
