import base64
import os
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError, as_completed
from typing import Dict, List, Optional

from openai import OpenAI
from api.logger import log_info, log_warning, log_error, log_success

from ..models.store import SimilarStore
from .llm_components import (
    build_error_prediction as build_error_prediction_component,
    build_message_content as build_message_content_component,
    build_prediction_prompt as build_prediction_prompt_component,
    compute_max_workers,
)


def _round_money(value) -> int:
    try:
        if value is None:
            return 0
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


class LLMPredictionService:
    """LLM预测服务"""

    def __init__(self, api_key: str, base_url: str, model: str):
        """
        初始化LLM客户端

        Args:
            api_key: OpenAI API密钥
            base_url: API基础URL
            model: 使用的模型名称
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.parallelism = self._get_int_env("TASK2_LLM_PARALLELISM", 3)
        self.max_tokens = self._get_int_env("TASK2_LLM_MAX_TOKENS", 2000)
        self.temperature = self._get_float_env("TASK2_LLM_TEMPERATURE", 0.2)
        self.request_timeout_sec = self._get_float_env("TASK2_LLM_REQUEST_TIMEOUT_SEC", 90.0)

    @staticmethod
    def _get_int_env(env_name: str, default: int) -> int:
        raw = os.getenv(env_name, str(default))
        try:
            return max(1, int(raw))
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _get_float_env(env_name: str, default: float) -> float:
        raw = os.getenv(env_name, str(default))
        try:
            return float(raw)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _remaining_seconds(deadline_monotonic: Optional[float]) -> Optional[float]:
        if deadline_monotonic is None:
            return None
        return deadline_monotonic - time.monotonic()

    def _resolve_request_timeout(self, deadline_monotonic: Optional[float]) -> float:
        timeout_sec = max(1.0, self.request_timeout_sec)
        remaining = self._remaining_seconds(deadline_monotonic)
        if remaining is None:
            return timeout_sec
        if remaining <= 0:
            raise TimeoutError("LLM阶段超时：无剩余预算")
        return max(1.0, min(timeout_sec, remaining))

    def _encode_image(self, image_path: str) -> str:
        """将图片编码为base64"""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _try_encode_image(self, image_path: str, image_role: str) -> Optional[str]:
        """
        尝试编码图片，失败时降级为文本说明。
        只尝试一次，不做重试。
        """
        if not image_path:
            log_warning(f"图片路径为空，{image_role}降级为文本说明")
            return None
        try:
            return self._encode_image(image_path)
        except Exception as exc:
            log_warning(
                f"{image_role}图片编码失败: {exc}；本次不重试图像发送，降级为文本说明"
            )
            return None

    def _build_message_content(
        self,
        prompt: str,
        reference_store_name: str,
        reference_store_image_b64: Optional[str],
        new_store_image_b64: Optional[str],
    ) -> List[Dict]:
        return build_message_content_component(
            prompt=prompt,
            reference_store_name=reference_store_name,
            reference_store_image_b64=reference_store_image_b64,
            new_store_image_b64=new_store_image_b64,
        )

    @staticmethod
    def _build_error_prediction(reference_store: SimilarStore, exc: Exception) -> dict:
        return build_error_prediction_component(reference_store, exc)

    @staticmethod
    def _build_timeout_prediction(reference_store: SimilarStore, message: str) -> dict:
        return {
            "reference_store": reference_store.store_name,
            "reference_sales": _round_money(
                reference_store.ml_reference_prediction or reference_store.avg_sales
            ),
            "similarity_score": reference_store.similarity_score,
            "prediction_text": f"TIMEOUT: {message}",
        }

    def _build_predict_sales_response(
        self,
        predictions: List[Optional[dict]],
        similar_stores: List[SimilarStore],
    ) -> dict:
        return {
            "predictions": [pred for pred in predictions if pred is not None],
            "similar_stores": similar_stores,
        }

    def _predict_sequential(
        self,
        predictions: List[Optional[dict]],
        new_store_image_b64: Optional[str],
        new_store_attrs: dict,
        similar_stores: List[SimilarStore],
        deadline_monotonic: Optional[float] = None,
    ) -> None:
        total = len(similar_stores)
        for idx, reference_store in enumerate(similar_stores, 1):
            log_info(f"  [{idx}/{total}] 预测参考店铺: {reference_store.store_name}...")
            try:
                remaining = self._remaining_seconds(deadline_monotonic)
                if remaining is not None and remaining <= 0:
                    raise TimeoutError("整体LLM预算已耗尽")
                predictions[idx - 1] = self._predict_single_store(
                    new_store_image_b64,
                    new_store_attrs,
                    reference_store,
                    deadline_monotonic=deadline_monotonic,
                )
                log_success(f"  ✓ 完成预测: {reference_store.store_name}")
            except TimeoutError as exc:
                log_warning(f"  ⚠ 预测超时 {reference_store.store_name}: {exc}")
                predictions[idx - 1] = self._build_timeout_prediction(reference_store, str(exc))
            except Exception as exc:
                log_error(f"  ✗ 预测失败 {reference_store.store_name}: {exc}")
                predictions[idx - 1] = self._build_error_prediction(reference_store, exc)

    def _predict_parallel(
        self,
        predictions: List[Optional[dict]],
        new_store_image_b64: Optional[str],
        new_store_attrs: dict,
        similar_stores: List[SimilarStore],
        max_workers: int,
        deadline_monotonic: Optional[float] = None,
    ) -> None:
        executor = ThreadPoolExecutor(max_workers=max_workers)
        future_to_idx = {}
        try:
            for idx, reference_store in enumerate(similar_stores):
                future = executor.submit(
                    self._predict_single_store,
                    new_store_image_b64,
                    new_store_attrs,
                    reference_store,
                    deadline_monotonic,
                )
                future_to_idx[future] = (idx, reference_store)

            overall_timeout = self._remaining_seconds(deadline_monotonic)
            if overall_timeout is not None and overall_timeout <= 0:
                raise FuturesTimeoutError()
            as_completed_iter = (
                as_completed(future_to_idx, timeout=overall_timeout)
                if overall_timeout is not None
                else as_completed(future_to_idx)
            )
            for future in as_completed_iter:
                idx, reference_store = future_to_idx[future]
                try:
                    predictions[idx] = future.result()
                    log_success(f"  ✓ 完成预测: {reference_store.store_name}")
                except TimeoutError as exc:
                    log_warning(f"  ⚠ 预测超时 {reference_store.store_name}: {exc}")
                    predictions[idx] = self._build_timeout_prediction(reference_store, str(exc))
                except Exception as exc:
                    log_error(f"  ✗ 预测失败 {reference_store.store_name}: {exc}")
                    predictions[idx] = self._build_error_prediction(reference_store, exc)
        except FuturesTimeoutError:
            log_warning("  ⚠ LLM并发预测超过截止时间，返回已完成结果并跳过剩余任务")
        finally:
            for future, (idx, reference_store) in future_to_idx.items():
                if predictions[idx] is not None:
                    continue
                if future.done():
                    try:
                        predictions[idx] = future.result()
                        continue
                    except Exception as exc:
                        predictions[idx] = self._build_error_prediction(reference_store, exc)
                        continue
                future.cancel()
                predictions[idx] = self._build_timeout_prediction(
                    reference_store,
                    "并发预测超时，已跳过",
                )
            executor.shutdown(wait=False, cancel_futures=True)

    def predict_sales(
        self,
        new_store_image: str,
        new_store_attrs: dict,
        similar_stores: List[SimilarStore],
        deadline_monotonic: Optional[float] = None,
    ) -> dict:
        """
        使用LLM预测新店铺销量 - 对每个Top5相似店铺分别预测（优化版：并发调用）

        Args:
            new_store_image: 新店铺卫星图路径
            new_store_attrs: 新店铺属性
            similar_stores: 相似店铺列表（Top5）

        Returns:
            包含预测结果和推理的字典
        """
        total = len(similar_stores)
        if total == 0:
            return {"predictions": [], "similar_stores": similar_stores}

        # 预先编码新店铺图片（只尝试一次，失败则降级）
        log_info("编码新店铺卫星图...")
        new_store_image_b64 = self._try_encode_image(new_store_image, "新店铺")

        predictions: List[Optional[dict]] = [None] * total
        max_workers = compute_max_workers(total, self.parallelism)
        log_info(
            f"开始LLM预测（样本数={total}, 并发度={max_workers}）..."
        )

        if max_workers <= 1:
            self._predict_sequential(
                predictions=predictions,
                new_store_image_b64=new_store_image_b64,
                new_store_attrs=new_store_attrs,
                similar_stores=similar_stores,
                deadline_monotonic=deadline_monotonic,
            )
        else:
            self._predict_parallel(
                predictions=predictions,
                new_store_image_b64=new_store_image_b64,
                new_store_attrs=new_store_attrs,
                similar_stores=similar_stores,
                max_workers=max_workers,
                deadline_monotonic=deadline_monotonic,
            )

        log_success("✓ 所有LLM预测完成")
        return self._build_predict_sales_response(predictions, similar_stores)
    
    def _predict_single_store(
        self,
        new_store_image_b64: Optional[str],
        new_store_attrs: dict,
        reference_store: SimilarStore,
        deadline_monotonic: Optional[float] = None,
    ) -> dict:
        """
        对单个参考店铺进行预测（内部方法，用于并发调用）
        
        Args:
            new_store_image_b64: 新店铺图片的base64编码（已预先编码）
            new_store_attrs: 新店铺属性
            reference_store: 参考店铺
            
        Returns:
            预测结果字典
        """
        # 编码参考店铺图片（失败则降级，不重试）
        reference_store_image_b64 = self._try_encode_image(
            reference_store.satellite_image_path,
            f"参考店铺[{reference_store.store_name}]",
        )

        # 构建prompt
        prompt = self._build_prediction_prompt(new_store_attrs, reference_store)

        # 准备消息内容
        content = self._build_message_content(
            prompt=prompt,
            reference_store_name=reference_store.store_name,
            reference_store_image_b64=reference_store_image_b64,
            new_store_image_b64=new_store_image_b64,
        )

        # 调用OpenAI API
        request_timeout_sec = self._resolve_request_timeout(deadline_monotonic)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            timeout=request_timeout_sec,
        )

        # 解析响应
        result_text = response.choices[0].message.content or ""

        return {
            "reference_store": reference_store.store_name,
            "reference_sales": _round_money(
                reference_store.ml_reference_prediction or reference_store.avg_sales
            ),
            "similarity_score": reference_store.similarity_score,
            "prediction_text": str(result_text),
        }

    def _build_prediction_prompt(self, new_store_attrs: dict, reference_store: SimilarStore) -> str:
        return build_prediction_prompt_component(new_store_attrs, reference_store)
