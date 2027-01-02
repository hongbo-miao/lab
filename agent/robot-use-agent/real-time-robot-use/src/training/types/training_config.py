from dataclasses import dataclass


@dataclass(frozen=True)
class CopyConfig:
    """Supervised fine-tuning (SFT): copy the expert."""

    example_count: int = 300
    epoch_count: int = 1
    batch_size: int = 8
    learning_rate: float = 1e-4


@dataclass(frozen=True)
class PracticeConfig:
    """Group Relative Policy Optimization (GRPO): practice, and keep what works."""

    update_count: int = 20
    group_count: int = 8
    group_size: int = 8
    batch_size: int = 8
    learning_rate: float = 2e-5
    only_mixed_groups: bool = True
