from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    seed: int = 42
    step_count: int = 6000
    batch_size: int = 128
    learning_rate: float = 1e-3
    weight_decay: float = 1e-4
