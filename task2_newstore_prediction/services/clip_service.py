import os
from concurrent.futures import ProcessPoolExecutor, TimeoutError
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context
from threading import Lock
from typing import List, Tuple

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from api.logger import log_info, log_success, log_warning

_WORKER_MODEL = None
_WORKER_PROCESSOR = None
_WORKER_DEVICE = None


def _resolve_device(preferred: str) -> str:
    value = (preferred or "").strip().lower()
    if value in {"cpu", "cuda", "mps"}:
        if value == "cuda" and not torch.cuda.is_available():
            return "cpu"
        if value == "mps" and not (hasattr(torch.backends, "mps") and torch.backends.mps.is_available()):
            return "cpu"
        return value

    # auto
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def _apply_torch_limits() -> None:
    thread_limit = os.getenv("TASK2_CLIP_TORCH_NUM_THREADS", "1")
    try:
        limit = max(1, int(thread_limit))
    except ValueError:
        limit = 1
    torch.set_num_threads(limit)
    if hasattr(torch, "set_num_interop_threads"):
        try:
            torch.set_num_interop_threads(limit)
        except RuntimeError:
            # 进程已启动并行计算后会抛错；此时保持当前设置即可。
            pass


def _resize_if_needed(image: Image.Image, max_side: int) -> Image.Image:
    if max_side <= 0:
        return image
    width, height = image.size
    if max(width, height) <= max_side:
        return image
    resized = image.copy()
    resized.thumbnail((max_side, max_side), Image.LANCZOS)
    return resized


def _get_worker_components(
    model_name: str,
    preferred_device: str,
    use_fast_processor: bool,
) -> Tuple[CLIPModel, CLIPProcessor, str]:
    global _WORKER_MODEL, _WORKER_PROCESSOR, _WORKER_DEVICE
    if _WORKER_MODEL is not None and _WORKER_PROCESSOR is not None:
        return _WORKER_MODEL, _WORKER_PROCESSOR, _WORKER_DEVICE

    _apply_torch_limits()
    resolved_device = _resolve_device(preferred_device)
    model = CLIPModel.from_pretrained(model_name).to(resolved_device)
    processor = CLIPProcessor.from_pretrained(model_name, use_fast=use_fast_processor)
    model.eval()

    _WORKER_MODEL = model
    _WORKER_PROCESSOR = processor
    _WORKER_DEVICE = resolved_device
    return _WORKER_MODEL, _WORKER_PROCESSOR, _WORKER_DEVICE


def _compute_image_embedding_worker(
    image_path: str,
    model_name: str,
    preferred_device: str,
    use_fast_processor: bool,
    max_image_side: int,
) -> np.ndarray:
    model, processor, device = _get_worker_components(
        model_name=model_name,
        preferred_device=preferred_device,
        use_fast_processor=use_fast_processor,
    )

    with Image.open(image_path) as img:
        image = img.convert("RGB")
    image = _resize_if_needed(image, max_image_side)
    inputs = processor(images=image, return_tensors="pt")
    if hasattr(inputs, "to"):
        inputs = inputs.to(device)
    else:
        inputs = {k: (v.to(device) if hasattr(v, "to") else v) for k, v in inputs.items()}

    with torch.no_grad():
        output = model.get_image_features(**inputs)
        features = output.pooler_output if hasattr(output, "pooler_output") else output
        if features.ndim == 1:
            features = features.unsqueeze(0)
        features = torch.nn.functional.normalize(features, dim=-1)

    embedding = features.cpu().numpy().reshape(-1).astype(np.float32, copy=False)
    return embedding


class CLIPEmbeddingService:
    """SatCLIP图像embedding服务 - 专门针对卫星图像优化"""

    def __init__(self, device: str = None, use_satclip: bool = False):
        """
        初始化CLIP模型

        Args:
            device: 设备 ('cuda' 或 'cpu')，默认自动检测
            use_satclip: 是否使用SatCLIP模型（需要特殊安装，默认False）
        """
        self.model_name = os.getenv("TASK2_CLIP_MODEL", "openai/clip-vit-base-patch32")
        self.device = device or os.getenv("TASK2_CLIP_DEVICE", "cpu")
        self.use_fast_processor = os.getenv("TASK2_CLIP_USE_FAST_PROCESSOR", "true").lower() == "true"
        self.max_image_side = max(128, int(os.getenv("TASK2_CLIP_MAX_IMAGE_SIDE", "1024")))
        self.isolate_process = os.getenv("TASK2_CLIP_ISOLATE_PROCESS", "true").lower() == "true"
        self.embedding_timeout_sec = float(os.getenv("TASK2_CLIP_EMBED_TIMEOUT_SEC", "45"))

        self.use_satclip = use_satclip
        self._process_pool = None
        self._pool_lock = Lock()

        # 进程隔离模式：模型在子进程中懒加载，主进程不触碰torch推理链路。
        if self.isolate_process:
            self._process_pool = self._create_process_pool()
            log_info("CLIP进程隔离模式已启用")
        else:
            # 加载模型 - 默认使用标准CLIP，因为它对RGB卫星图效果很好
            if use_satclip:
                # SatCLIP需要特殊的加载方式和多光谱图像（13通道）
                # 目前不支持，回退到标准CLIP
                print("注意: SatCLIP需要特殊安装，使用标准CLIP代替")
                self._load_standard_clip()
            else:
                self._load_standard_clip()
            self.model.eval()

    @staticmethod
    def _to_feature_tensor(output):
        """
        兼容不同transformers版本返回：
        - 新版本: 直接返回Tensor
        - 旧行为/兼容对象: 含pooler_output属性
        """
        if hasattr(output, "pooler_output"):
            return output.pooler_output
        return output

    def _load_standard_clip(self):
        """加载标准CLIP模型作为备选"""
        log_info("正在加载标准CLIP模型...")
        _apply_torch_limits()
        resolved_device = _resolve_device(self.device)
        self.model = CLIPModel.from_pretrained(self.model_name).to(resolved_device)
        self.processor = CLIPProcessor.from_pretrained(
            self.model_name,
            use_fast=self.use_fast_processor,
        )
        self.device = resolved_device
        self.use_satclip = False
        log_success("标准CLIP模型加载成功")

    @staticmethod
    def _create_process_pool() -> ProcessPoolExecutor:
        ctx = get_context("spawn")
        return ProcessPoolExecutor(max_workers=1, mp_context=ctx)

    def _reset_process_pool(self) -> None:
        with self._pool_lock:
            old_pool = self._process_pool
            self._process_pool = self._create_process_pool()
        if old_pool is not None:
            old_pool.shutdown(wait=False, cancel_futures=True)

    def _get_image_embedding_isolated(self, image_path: str) -> np.ndarray:
        with self._pool_lock:
            pool = self._process_pool

        if pool is None:
            self._reset_process_pool()
            with self._pool_lock:
                pool = self._process_pool

        future = pool.submit(
            _compute_image_embedding_worker,
            image_path,
            self.model_name,
            self.device,
            self.use_fast_processor,
            self.max_image_side,
        )
        try:
            embedding = future.result(timeout=self.embedding_timeout_sec)
        except TimeoutError as exc:
            future.cancel()
            raise RuntimeError(
                f"CLIP embedding超时（>{self.embedding_timeout_sec:.0f}s）: {image_path}"
            ) from exc
        except BrokenProcessPool as exc:
            self._reset_process_pool()
            raise RuntimeError("CLIP隔离子进程异常退出，已重建进程池") from exc
        except Exception as exc:
            raise RuntimeError(f"CLIP隔离推理失败: {exc}") from exc

        return np.asarray(embedding, dtype=np.float32).reshape(-1)

    def get_image_embedding(self, image_path: str) -> np.ndarray:
        """
        获取图像的embedding向量

        Args:
            image_path: 图片路径

        Returns:
            512维的embedding向量
        """
        # 加载并预处理图像
        log_info(f"    → 加载图像: {image_path}")
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片不存在: {image_path}")
        with Image.open(image_path) as img:
            image = img.convert("RGB")
        log_info(f"    → 图像尺寸: {image.size}")
        image = _resize_if_needed(image, self.max_image_side)

        if self.isolate_process:
            log_info("    → 预处理图像（resize, normalize）...")
            log_info("    → 通过CLIP模型生成embedding...")
            embedding = self._get_image_embedding_isolated(image_path)
            log_info(f"    → 生成完成，向量维度: {len(embedding)}")
            return embedding

        # 直接模式：在当前进程执行
        embedding = self._get_image_embedding_direct(image_path)
        log_info(f"    → 生成完成，向量维度: {len(embedding)}")
        return embedding

    def batch_get_embeddings(self, image_paths: List[str], batch_size: int = 8) -> np.ndarray:
        """
        批量获取图像embedding

        Args:
            image_paths: 图片路径列表
            batch_size: 批处理大小

        Returns:
            shape为(n, 512)的embedding矩阵
        """
        if not image_paths:
            return np.empty((0, 512), dtype=np.float32)

        if self.isolate_process:
            embeddings = [self.get_image_embedding(path) for path in image_paths]
            return np.vstack(embeddings)

        embeddings = []

        # 分批处理
        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i:i + batch_size]

            # 加载批量图像
            images = []
            for path in batch_paths:
                with Image.open(path) as img:
                    images.append(img.convert("RGB"))

            # 批量处理
            inputs = self.processor(images=images, return_tensors="pt", padding=True).to(self.device)

            with torch.no_grad():
                output = self.model.get_image_features(**inputs)
                batch_features = self._to_feature_tensor(output)
                batch_features = torch.nn.functional.normalize(batch_features, dim=-1)

            # 转换为numpy
            batch_embeddings = batch_features.cpu().numpy()
            embeddings.append(batch_embeddings)

        return np.vstack(embeddings)

    def _get_image_embedding_direct(self, image_path: str) -> np.ndarray:
        log_info("    → 预处理图像（resize, normalize）...")
        with Image.open(image_path) as img:
            image = img.convert("RGB")
        image = _resize_if_needed(image, self.max_image_side)
        inputs = self.processor(images=image, return_tensors="pt").to(self.device)

        log_info("    → 通过CLIP模型生成embedding...")
        with torch.no_grad():
            output = self.model.get_image_features(**inputs)
            image_features = self._to_feature_tensor(output)
            if image_features.ndim == 1:
                image_features = image_features.unsqueeze(0)
            image_features = torch.nn.functional.normalize(image_features, dim=-1)

        return image_features.cpu().numpy().reshape(-1).astype(np.float32, copy=False)

    def close(self) -> None:
        with self._pool_lock:
            pool = self._process_pool
            self._process_pool = None
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)
            log_warning("CLIP隔离进程池已关闭")

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
