import logging
from pathlib import Path

import torch
from datasets import load_dataset
from peft import LoraConfig
from trl import RLOOConfig, RLOOTrainer

logger = logging.getLogger(__name__)

POLICY_MODEL_NAME = "Qwen/Qwen3-0.6B"
REWARD_MODEL_NAME = "Skywork/Skywork-Reward-V2-Qwen3-0.6B"
DATASET_NAME = "trl-lib/tldr"
OUTPUT_DIRECTORY = Path("output")
MAX_POST_CHARACTERS = 1000


def build_prompt(post: str) -> list[dict[str, str]]:
    content = post.removesuffix("TL;DR:").strip()
    return [
        {
            "role": "user",
            "content": f"Summarize this Reddit post in one or two sentences.\n\n{content}",
        },
    ]


def main() -> None:
    # Short posts only, to keep training fast
    dataset = (
        load_dataset(DATASET_NAME)
        .filter(lambda example: len(example["prompt"]) <= MAX_POST_CHARACTERS)
        .map(
            lambda example: {"prompt": build_prompt(example["prompt"])},
            remove_columns=["completion"],
        )
    )

    training_config = RLOOConfig(
        output_dir=str(OUTPUT_DIRECTORY),
        model_init_kwargs={"dtype": "bfloat16"},
        use_cpu=not torch.accelerator.is_available(),
        # Number of summaries G per post, each one compared with the other G - 1
        num_generations=4,
        # Counts summaries, not posts: 16 summaries are 4 posts
        per_device_train_batch_size=16,
        per_device_eval_batch_size=16,
        max_steps=50,
        learning_rate=1e-4,
        max_completion_length=64,
        # KL penalty coefficient, keeps the policy close to the original model
        beta=0.05,
        # Without this, Qwen3 thinks before it answers
        chat_template_kwargs={"enable_thinking": False},
        logging_steps=5,
        save_steps=10,
        report_to="none",
    )

    trainer = RLOOTrainer(
        model=POLICY_MODEL_NAME,
        reward_funcs=REWARD_MODEL_NAME,
        args=training_config,
        train_dataset=dataset["train"],
        eval_dataset=dataset["validation"].select(range(16)),
        peft_config=LoraConfig(
            r=32,
            lora_alpha=64,
            target_modules="all-linear",
            task_type="CAUSAL_LM",
        ),
    )

    reward_metric = f"eval_rewards/{Path(REWARD_MODEL_NAME).name}/mean"
    reward_before = trainer.evaluate()[reward_metric]
    trainer.train()
    reward_after = trainer.evaluate()[reward_metric]
    logger.info(
        f"Reward on unseen posts: {reward_before:.2f} before, {reward_after:.2f} after",
    )

    trainer.save_model()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
