import random

from agent.conversation import Conversation
from agent.episode import Episode
from agent.types.style import Style
from robot.utils.create_scene import create_scene
from training.expert import solve
from transformers import PreTrainedTokenizerBase


def create_examples(
    tokenizer: PreTrainedTokenizerBase,
    style: Style,
    count: int,
) -> list[Conversation]:
    """Let the expert try tasks, and keep the same number of successful tries of each kind."""
    examples: list[Conversation] = []
    seed = 0
    while len(examples) < count:
        kind = style.practiced_kinds[len(examples) % len(style.practiced_kinds)]
        episode = Episode(tokenizer, create_scene(seed, kind), style, seed)
        solve(episode, style, random.Random(seed))  # noqa: S311
        if episode.success:
            examples.append(episode.conversation)
        seed += 1
    return examples
