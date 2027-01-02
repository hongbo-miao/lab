from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    step_count: int = 20_000_000
    world_count: int = 512
    rollout_length: int = 32
    epoch_count: int = 5
    batch_size: int = 4096
    learning_rate: float = 0.0005
    start_noise: float = 0.6
    discount_factor: float = 0.99
    gae_lambda: float = 0.95
    clip_range: float = 0.2
    entropy_weight: float = 0.001
    max_gradient_norm: float = 1
    check_interval: int = 50
