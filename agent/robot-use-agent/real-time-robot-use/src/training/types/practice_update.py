from dataclasses import dataclass


@dataclass(frozen=True)
class PracticeUpdate:
    """What happened in one update, for the learning curve."""

    success_rate: float
    look_twice_rate: float
    mixed_group_count: int
    play_seconds: float
    learn_seconds: float
