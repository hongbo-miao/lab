from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    seed: int = 42
    total_step_count: int = 3_000_000
    rocket_count: int = 64
    rollout_step_count: int = 256
    epoch_count: int = 5
    minibatch_size: int = 512
    learning_rate: float = 1e-3
    discount_factor: float = 0.995  # $\gamma$
