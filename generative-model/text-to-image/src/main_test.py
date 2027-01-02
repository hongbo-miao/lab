from pathlib import Path

from diffusers import (
    AutoencoderKLFlux2,
    FlowMatchEulerDiscreteScheduler,
    Flux3DistilledAutoBlocks,
    Flux3Transformer2DModel,
)
from main import ImageGenerator
from PIL import Image
from transformers import (
    Qwen2Tokenizer,
    Qwen2VLImageProcessor,
    Qwen3_5Config,
    Qwen3_5ForConditionalGeneration,
    Qwen3VLConfig,
    Qwen3VLForConditionalGeneration,
    Qwen3VLProcessor,
    Qwen3VLVideoProcessor,
)

HIDDEN_SIZE = 16
SPECIAL_TOKENS = [
    "<|endoftext|>",
    "<|image_pad|>",
    "<|video_pad|>",
    "<|vision_start|>",
    "<|vision_end|>",
]
TOKENS = [*SPECIAL_TOKENS, "a"]
VISION_CONFIG = {
    "depth": 1,
    "hidden_size": 16,
    "intermediate_size": 16,
    "num_heads": 2,
    "out_hidden_size": HIDDEN_SIZE,
    "num_position_embeddings": 16,
}
TEXT_CONFIG = {
    "vocab_size": len(TOKENS),
    "hidden_size": HIDDEN_SIZE,
    "intermediate_size": 16,
    "num_attention_heads": 2,
    "num_key_value_heads": 1,
    "head_dim": 8,
    "pad_token_id": 0,
}


def save_tiny_pipeline(model_dir: Path) -> None:
    processor = Qwen3VLProcessor(
        image_processor=Qwen2VLImageProcessor(),
        tokenizer=Qwen2Tokenizer(
            vocab={token: index for index, token in enumerate(TOKENS)},
            merges=[],
        ),
        video_processor=Qwen3VLVideoProcessor(),
        chat_template="a",
    )
    prompt_upsampler = Qwen3_5ForConditionalGeneration(
        Qwen3_5Config(
            text_config={**TEXT_CONFIG, "num_hidden_layers": 4},
            vision_config=VISION_CONFIG,
        ),
    )
    # Write "a" and stop, because random weights would generate up to the token limit
    prompt_upsampler.generation_config.suppress_tokens = list(
        range(len(SPECIAL_TOKENS)),
    )
    prompt_upsampler.generation_config.eos_token_id = TOKENS.index("a")
    pipe = Flux3DistilledAutoBlocks().init_pipeline()
    pipe.update_components(
        prompt_upsampler=prompt_upsampler,
        prompt_upsampler_processor=processor,
        text_encoder=Qwen3VLForConditionalGeneration(
            Qwen3VLConfig(
                # The pipeline reads the output of every fourth text encoder layer up to 32
                text_config={**TEXT_CONFIG, "num_hidden_layers": 32},
                vision_config={**VISION_CONFIG, "deepstack_visual_indexes": [0]},
            ),
        ),
        tokenizer=processor,
        vae=AutoencoderKLFlux2(
            block_out_channels=(8, 8, 8, 8),
            layers_per_block=1,
            latent_channels=4,
            norm_num_groups=4,
        ),
        transformer=Flux3Transformer2DModel(
            in_channels=16,
            cond_in_channels=16,
            num_layers=1,
            num_single_layers=1,
            attention_head_dim=16,
            num_attention_heads=2,
            joint_attention_dim=HIDDEN_SIZE * 8,
            axes_dims_rope=(4, 4, 4, 4),
            flow_map=True,
        ),
        scheduler=FlowMatchEulerDiscreteScheduler(),
    )
    pipe.save_pretrained(str(model_dir))


class TestImageGenerator:
    def test_generates_image_from_saved_model(self, tmp_path: Path) -> None:
        model_dir = tmp_path / "model"
        output_dir = tmp_path / "output"
        save_tiny_pipeline(model_dir)

        ImageGenerator.generate_images(
            pipe=ImageGenerator.create_pipeline(str(model_dir)),
            prompt="A sunset",
            output_dir=output_dir,
            width=64,
            height=64,
            inference_step_number=2,
        )

        [image_path] = output_dir.glob("*.png")
        with Image.open(image_path) as image:
            assert image.size == (64, 64)
