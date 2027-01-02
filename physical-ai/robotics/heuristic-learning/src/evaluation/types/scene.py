from dataclasses import dataclass

from evaluation.types.episodes import Episodes


@dataclass(frozen=True)
class Scene:
    """One clip of the video, with the same episodes for each method."""

    title: str
    episodes_by_name: dict[str, Episodes]
    episode: int = 0
