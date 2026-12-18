import numpy as np
from PIL import Image
from video_embeddings import (
    IMAGE_SIZE,
    IMAGENET_MEAN,
    IMAGENET_STD,
    RESIZE_SHORTER_SIDE,
    normalize,
    preprocess,
)


def pillow_preprocess(pixels: np.ndarray) -> np.ndarray:
    """Run the DINOv2 image processor's steps in Pillow, the reference the Rust version follows."""
    image = Image.fromarray(pixels)
    scale = RESIZE_SHORTER_SIDE / min(image.size)
    image = image.resize(
        (round(image.width * scale), round(image.height * scale)),
        Image.Resampling.BICUBIC,
    )
    left = (image.width - IMAGE_SIZE) // 2
    top = (image.height - IMAGE_SIZE) // 2
    image = image.crop((left, top, left + IMAGE_SIZE, top + IMAGE_SIZE))
    scaled = np.asarray(image, dtype=np.float32) / 255.0
    return ((scaled - IMAGENET_MEAN) / IMAGENET_STD).transpose(2, 0, 1)


class TestPreprocess:
    def test_output_is_normalized_224_crop(self) -> None:
        pixels = preprocess([np.full((480, 640, 3), (124, 116, 104), dtype=np.uint8)])
        assert pixels.shape == (1, 3, 224, 224)
        # ImageNet mean color maps to about zero
        assert np.abs(pixels).max() < 0.02

    def test_matches_pillow(self) -> None:
        rng = np.random.default_rng(0)
        y, x = np.mgrid[0:480, 0:640]
        smooth = np.stack([x * 255 / 640, y * 255 / 480, (x + y) * 255 / 1120], axis=-1)
        images = [
            np.clip(smooth + rng.normal(0, 20, smooth.shape), 0, 255).astype(np.uint8),
            rng.integers(0, 256, (720, 1280, 3), dtype=np.uint8),
        ]
        for image, pixels in zip(images, preprocess(images), strict=True):
            # Fixed-point rounding differs: at most 2 of 255 levels, under half a level on average
            levels = np.abs(pixels - pillow_preprocess(image)) * 255 * min(IMAGENET_STD)
            assert levels.max() <= 2.01
            assert levels.mean() < 0.5


class TestNormalize:
    def test_rows_have_unit_length(self) -> None:
        vectors = normalize(np.array([[3.0, 4.0], [0.0, 2.0]]))
        assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0)
