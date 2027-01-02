import logging
import random

import torch
from agent.types.style import Style
from training.types.training_config import CopyConfig
from training.utils.calculate_log_probabilities import calculate_log_probabilities
from training.utils.create_examples import create_examples
from training.utils.free_memory import free_memory
from transformers import PreTrainedModel, PreTrainedTokenizerBase

logger = logging.getLogger(__name__)


def copy_expert(
    model: PreTrainedModel,
    tokenizer: PreTrainedTokenizerBase,
    style: Style,
    config: CopyConfig,
) -> None:
    """Make every token that the expert wrote more likely."""
    examples = create_examples(tokenizer, style, config.example_count)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.learning_rate)
    rng = random.Random(0)  # noqa: S311
    batches = [
        batch
        for _ in range(config.epoch_count)
        for batch in create_batches(
            rng.sample(examples, len(examples)),
            config.batch_size,
        )
    ]
    for step, batch in enumerate(batches, start=1):
        # Start gently, and slow down toward the end
        progress = min(step / 10, 1 - 0.9 * step / len(batches))
        optimizer.param_groups[0]["lr"] = config.learning_rate * progress
        log_probabilities, is_answer = calculate_log_probabilities(model, batch)
        loss = -log_probabilities[is_answer].mean()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        optimizer.zero_grad()
        free_memory()
        if step % 10 == 0:
            logger.info(f"Copy step {step}/{len(batches)}, loss {loss.item():.3f}")


def create_batches[T](items: list[T], size: int) -> list[list[T]]:
    return [items[start : start + size] for start in range(0, len(items), size)]
