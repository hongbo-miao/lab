from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    seeds: tuple[int, ...] = (0, 1, 2)
    step_count: int = 10_000_000
    world_count: int = 256
    rollout_length: int = 64
    epoch_count: int = 8
    batch_size: int = 1024
    learning_rate: float = 0.001
    start_noise: float = 1.0
    discount_factor: float = 0.99
    gae_lambda: float = 0.95
    clip_range: float = 0.2
    entropy_weight: float = 0.003
    max_gradient_norm: float = 1
    check_interval: int = 50
