from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    seed: int = 42
    iteration_count: int = 100
    epoch_count: int = 8
    batch_size: int = 4096
    learning_rate: float = 1e-3
    clip_range: float = 0.2
    discount_trace: float = 0.95
