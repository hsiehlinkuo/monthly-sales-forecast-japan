import tempfile
import unittest
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
from PIL import Image

from task2_newstore_prediction.services.clip_service import CLIPEmbeddingService


class _Batch(dict):
    def to(self, _device):
        return self


class _FakeProcessor:
    def __call__(self, images, return_tensors="pt", padding=False):  # noqa: ARG002
        if isinstance(images, list):
            batch = len(images)
        else:
            batch = 1
        return _Batch(
            {
                "pixel_values": torch.ones((batch, 3, 32, 32), dtype=torch.float32),
            }
        )


class _FakeTensorModel:
    def to(self, _device):
        return self

    def eval(self):
        return self

    def get_image_features(self, **kwargs):
        batch = int(kwargs["pixel_values"].shape[0])
        return torch.ones((batch, 512), dtype=torch.float32)


class _FakeOutputWithPooler:
    def __init__(self, tensor):
        self.pooler_output = tensor


class _FakePoolerModel(_FakeTensorModel):
    def get_image_features(self, **kwargs):
        batch = int(kwargs["pixel_values"].shape[0])
        tensor = torch.ones((batch, 512), dtype=torch.float32)
        return _FakeOutputWithPooler(tensor)


class Task2ClipServiceTests(unittest.TestCase):
    def setUp(self):
        self._env_patch = patch.dict(
            os.environ,
            {
                "TASK2_CLIP_ISOLATE_PROCESS": "false",
                "TASK2_CLIP_DEVICE": "cpu",
            },
            clear=False,
        )
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp_dir.cleanup)

    def _make_image(self, filename: str) -> str:
        path = Path(self.tmp_dir.name) / filename
        Image.new("RGB", (16, 16), color=(10, 20, 30)).save(path)
        return str(path)

    @patch("task2_newstore_prediction.services.clip_service.CLIPProcessor.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.CLIPModel.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.torch.cuda.is_available", return_value=False)
    def test_get_image_embedding_with_tensor_output(
        self,
        _mock_cuda,
        mock_model,
        mock_processor,
    ):
        mock_model.return_value = _FakeTensorModel()
        mock_processor.return_value = _FakeProcessor()
        service = CLIPEmbeddingService()

        embedding = service.get_image_embedding(self._make_image("tensor.png"))

        self.assertEqual(embedding.shape, (512,))
        self.assertTrue(np.isfinite(embedding).all())
        self.assertAlmostEqual(float(np.linalg.norm(embedding)), 1.0, places=5)

    @patch("task2_newstore_prediction.services.clip_service.CLIPProcessor.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.CLIPModel.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.torch.cuda.is_available", return_value=False)
    def test_get_image_embedding_with_pooler_output_object(
        self,
        _mock_cuda,
        mock_model,
        mock_processor,
    ):
        mock_model.return_value = _FakePoolerModel()
        mock_processor.return_value = _FakeProcessor()
        service = CLIPEmbeddingService()

        embedding = service.get_image_embedding(self._make_image("pooler.png"))

        self.assertEqual(embedding.shape, (512,))
        self.assertTrue(np.isfinite(embedding).all())
        self.assertAlmostEqual(float(np.linalg.norm(embedding)), 1.0, places=5)

    @patch("task2_newstore_prediction.services.clip_service.CLIPProcessor.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.CLIPModel.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.torch.cuda.is_available", return_value=False)
    def test_batch_get_embeddings_shape(
        self,
        _mock_cuda,
        mock_model,
        mock_processor,
    ):
        mock_model.return_value = _FakeTensorModel()
        mock_processor.return_value = _FakeProcessor()
        service = CLIPEmbeddingService()

        image_paths = [
            self._make_image("b1.png"),
            self._make_image("b2.png"),
            self._make_image("b3.png"),
        ]
        embeddings = service.batch_get_embeddings(image_paths, batch_size=2)

        self.assertEqual(embeddings.shape, (3, 512))
        self.assertTrue(np.isfinite(embeddings).all())

    @patch("task2_newstore_prediction.services.clip_service.CLIPProcessor.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.CLIPModel.from_pretrained")
    @patch("task2_newstore_prediction.services.clip_service.torch.cuda.is_available", return_value=False)
    def test_batch_get_embeddings_empty_input(
        self,
        _mock_cuda,
        mock_model,
        mock_processor,
    ):
        mock_model.return_value = _FakeTensorModel()
        mock_processor.return_value = _FakeProcessor()
        service = CLIPEmbeddingService()

        embeddings = service.batch_get_embeddings([], batch_size=2)

        self.assertEqual(embeddings.shape, (0, 512))


if __name__ == "__main__":
    unittest.main()
