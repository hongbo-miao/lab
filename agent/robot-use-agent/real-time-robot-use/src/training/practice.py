import logging
import time
from collections.abc import Callable
from dataclasses import replace

import torch
from agent.conversation import Conversation
from agent.episode import Episode
from agent.play import play
from agent.types.options import Options
from agent.types.style import Style
from evaluation.utils.looked_twice import looked_twice
from robot.utils.create_scene import create_scene
from training.copy_expert import create_batches
from training.types.practice_update import PracticeUpdate
from training.types.training_config import PracticeConfig
from training.utils.calculate_advantages import calculate_advantages
from training.utils.calculate_log_probabilities import calculate_log_probabilities
from transformers import PreTrainedModel, PreTrainedTokenizerBase

logger = logging.getLogger(__name__)

FIRST_PRACTICE_SEED = 1_000_000


def practice(
    model: PreTrainedModel,
    tokenizer: PreTrainedTokenizerBase,
    style: Style,
    options: Options,
    config: PracticeConfig,
    on_update: Callable[[PracticeUpdate], None],
) -> None:
    """Try each task several times, and make the tries that worked more likely."""
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=config.learning_rate,
        weight_decay=0,
    )
    seed = FIRST_PRACTICE_SEED
    for update in range(1, config.update_count + 1):
        start = time.perf_counter()
        episodes = []
        for group in range(config.group_count):
            kind = style.practiced_kinds[(seed + group) % len(style.practiced_kinds)]
            scene = create_scene(seed + group, kind)
            episodes += [
                Episode(tokenizer, scene, style, seed * 100 + group * 10 + index)
                for index in range(config.group_size)
            ]
        seed += config.group_count
        play(model, tokenizer, episodes, replace(options, temperature=1))
        play_seconds = time.perf_counter() - start

        start = time.perf_counter()
        groups = create_batches(episodes, config.group_size)
        tries: list[tuple[Conversation, float]] = []
        mixed_group_count = 0
        for group_episodes in groups:
            successes = [episode.success for episode in group_episodes]
            is_mixed = any(successes) and not all(successes)
            mixed_group_count += is_mixed
            if is_mixed or not config.only_mixed_groups:
                conversations = [episode.conversation for episode in group_episodes]
                tries += zip(
                    conversations,
                    calculate_advantages(successes),
                    strict=True,
                )
        if tries:
            # Count all tries, so that an update with few mixed groups stays small
            answer_token_count = sum(
                sum(episode.conversation.is_answer) for episode in episodes
            )
            learn_from_tries(
                model,
                optimizer,
                tries,
                answer_token_count,
                config.batch_size,
            )
        result = PracticeUpdate(
            success_rate=sum(episode.success for episode in episodes) / len(episodes),
            look_twice_rate=sum(map(looked_twice, episodes)) / len(episodes),
            mixed_group_count=mixed_group_count,
            play_seconds=play_seconds,
            learn_seconds=time.perf_counter() - start,
        )
        logger.info(f"Practice update {update}/{config.update_count}, {result}")
        on_update(result)


def learn_from_tries(
    model: PreTrainedModel,
    optimizer: torch.optim.Optimizer,
    tries: list[tuple[Conversation, float]],
    answer_token_count: int,
    batch_size: int,
) -> None:
    # Similar lengths together waste less time on padding
    tries = sorted(tries, key=lambda one_try: len(one_try[0].tokens))
    for batch in create_batches(tries, batch_size):
        log_probabilities, is_answer = calculate_log_probabilities(
            model,
            [conversation for conversation, _ in batch],
        )
        advantages = torch.tensor([advantage for _, advantage in batch])
        weighted = log_probabilities * advantages[:, None].to(model.device)
        loss = -weighted[is_answer].sum() / answer_token_count
        loss.backward()
        if model.device.type == "mps":
            torch.mps.empty_cache()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    optimizer.step()
    optimizer.zero_grad()
