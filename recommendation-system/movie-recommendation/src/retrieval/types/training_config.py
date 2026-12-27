from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    epoch_count: int = 30
    evaluation_interval: int = 5
    batch_size: int = 128
    learning_rate: float = 1e-3
    weight_decay: float = 0.01
