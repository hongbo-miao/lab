import logging
from datetime import UTC, datetime
from pathlib import Path
from random import SystemRandom

import torch
from diffusers import Flux2KleinPipeline

logger = logging.getLogger(__name__)


class ImageGenerator:
    @staticmethod
    def get_device() -> torch.device:
        return torch.device(
            "cuda"
            if torch.cuda.is_available()
            else "mps"
            if torch.backends.mps.is_available()
            else "cpu",
        )

    @staticmethod
    def create_pipeline(model_id: str) -> Flux2KleinPipeline:
        pipe = Flux2KleinPipeline.from_pretrained(
            model_id,
            torch_dtype=torch.bfloat16,
        )
        return pipe.to(ImageGenerator.get_device())

    @staticmethod
    def generate_images(
        pipe: Flux2KleinPipeline,
        prompt: str,
        output_dir: Path,
        image_number: int = 1,
        width: int = 1024,
        height: int = 1024,
        inference_step_number: int = 4,
        seed: int | None = None,
    ) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)

        # Set up seed for reproducibility
        if seed is None:
            seed = SystemRandom().randint(0, 2**32 - 1)

        device = ImageGenerator.get_device()
        generator = torch.Generator(device).manual_seed(seed)
        try:
            # Generate images
            result = pipe(
                prompt=prompt,
                num_images_per_prompt=image_number,
                width=width,
                height=height,
                num_inference_steps=inference_step_number,
                guidance_scale=1.0,
                generator=generator,
            )

            # Save images
            for idx, image in enumerate(result.images):
                timestamp = datetime.now(tz=UTC).strftime("%Y%m%d_%H%M%S")
                path = output_dir / f"{timestamp}_{idx}.png"
                image.save(path)

        except Exception:
            logger.exception("Error generating images")


def main() -> None:
    pipe = ImageGenerator.create_pipeline(
        model_id="black-forest-labs/FLUX.2-klein-4B",
    )

    ImageGenerator.generate_images(
        pipe=pipe,
        prompt="A beautiful sunset over mountains, highly detailed, majestic",
        image_number=1,
        width=1024,
        height=1024,
        # The model is distilled to generate images in 4 steps
        inference_step_number=4,
        seed=None,
        output_dir=Path("output"),
    )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
