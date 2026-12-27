import numpy as np
import onnxruntime
from huggingface_hub import hf_hub_download
from recording_lance._core import images_to_model_input

MODEL_REPOSITORY_ID = "onnx-community/dinov2-small"
MODEL_REVISION = "8b1f705a3a7f6f062f6bdd21986c1583d3ef105d"
EMBEDDING_DIMENSION = 384
IMAGE_SIZE = 224
RESIZE_SHORTER_SIDE = 256
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)
BATCH_SIZE = 32


def preprocess(images: list[np.ndarray]) -> np.ndarray:
    """Resize, center crop and normalize RGB images like the DINOv2 image processor, in Rust; returns (n, 3, 224, 224)."""
    return images_to_model_input(
        images,
        RESIZE_SHORTER_SIDE,
        IMAGE_SIZE,
        IMAGENET_MEAN,
        IMAGENET_STD,
    )


class Embedder:
    def __init__(self, threads: int) -> None:
        """Load the model; threads is the CPUs this process may use, since onnxruntime otherwise starts one per core."""
        model_path = hf_hub_download(
            MODEL_REPOSITORY_ID,
            "onnx/model.onnx",
            revision=MODEL_REVISION,
        )
        # On a GPU when onnxruntime-gpu and a GPU are there, otherwise on CPU
        available = onnxruntime.get_available_providers()
        if "CUDAExecutionProvider" in available:
            # Load the CUDA and cuDNN libraries that come from the nvidia-* wheels
            onnxruntime.preload_dlls()
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        self.session = onnxruntime.InferenceSession(
            model_path,
            options,
            providers=[
                provider
                for provider in ("CUDAExecutionProvider", "CPUExecutionProvider")
                if provider in available
            ],
        )
        self.input_name = self.session.get_inputs()[0].name

    def embed(self, images: list[np.ndarray]) -> np.ndarray:
        """Return L2-normalized CLS embeddings of RGB uint8 images, shape (len(images), 384)."""
        batches = []
        for start in range(0, len(images), BATCH_SIZE):
            pixels = preprocess(images[start : start + BATCH_SIZE])
            hidden = self.session.run(None, {self.input_name: pixels})[0]
            batches.append(hidden[:, 0, :])
        if not batches:
            return np.zeros((0, EMBEDDING_DIMENSION), dtype=np.float32)
        return normalize(np.concatenate(batches).astype(np.float32))


def normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=-1, keepdims=True)
    return vectors / np.maximum(norms, 1e-12)
