from typing import List

import numpy as np
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from api.logger import log_info, log_success


class CLIPEmbeddingService:
    """SatCLIP图像embedding服务 - 专门针对卫星图像优化"""

    def __init__(self, device: str = None, use_satclip: bool = False):
        """
        初始化CLIP模型

        Args:
            device: 设备 ('cuda' 或 'cpu')，默认自动检测
            use_satclip: 是否使用SatCLIP模型（需要特殊安装，默认False）
        """
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        self.use_satclip = use_satclip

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
        self.model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(self.device)
        self.processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        self.use_satclip = False
        log_success("标准CLIP模型加载成功")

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
        image = Image.open(image_path).convert("RGB")
        log_info(f"    → 图像尺寸: {image.size}")

        # 使用processor处理图像
        log_info(f"    → 预处理图像（resize, normalize）...")
        inputs = self.processor(images=image, return_tensors="pt").to(self.device)

        # 生成embedding
        log_info(f"    → 通过CLIP模型生成embedding...")
        with torch.no_grad():
            output = self.model.get_image_features(**inputs)
            image_features = self._to_feature_tensor(output)
            if image_features.ndim == 1:
                image_features = image_features.unsqueeze(0)
            image_features = torch.nn.functional.normalize(image_features, dim=-1)

        # 转换为numpy数组
        embedding = image_features.cpu().numpy().reshape(-1)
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
