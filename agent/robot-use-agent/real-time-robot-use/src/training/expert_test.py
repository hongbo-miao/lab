import random

import pytest
from agent.episode import Episode
from agent.types.style import Style
from robot.types.task_kind import TaskKind
from robot.utils.create_scene import create_scene
from training import expert


class WordTokenizer:
    """Enough of a tokenizer for an episode without a model."""

    def encode(self, text: str, **_: object) -> list[int]:
        return [len(word) for word in text.split()]


class TestSolve:
    @pytest.mark.parametrize("kind", TaskKind)
    def test_an_expert_that_always_looks_twice_solves_every_kind(
        self,
        kind: TaskKind,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(expert, "LOOK_TWICE_CHANCE", 1)
        episode = Episode(WordTokenizer(), create_scene(0, kind), Style.NOTES, seed=0)
        expert.solve(episode, Style.NOTES, random.Random(0))  # noqa: S311
        assert episode.success

    def test_notes_change_no_code(self) -> None:
        codes = []
        for style in (Style.MANY_TASKS, Style.NOTES):
            scene = create_scene(0, TaskKind.TALL_PLATE_TOWER)
            episode = Episode(WordTokenizer(), scene, style, seed=0)
            expert.solve(episode, style, random.Random(0))  # noqa: S311
            lines = "\n".join(episode.answers).split("\n")
            codes.append([line for line in lines if not line.startswith("#")])
        assert codes[0] == codes[1]
