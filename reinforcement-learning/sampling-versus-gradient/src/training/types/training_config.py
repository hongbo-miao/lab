from dataclasses import dataclass


@dataclass(frozen=True)
class TrainingConfig:
    seeds: tuple[int, ...] = (0, 1, 2)
    max_training_seconds: float = 120
    episode_length: int = 100
    policy_learning_rate: float = 0.003
    max_gradient_norm: float = 1

    # Sampling (PPO)
    sampling_episode_count: int = 8
    sampling_learning_rate: float = 0.001
    sampling_epoch_count: int = 8
    sampling_batch_size: int = 200
    start_noise: float = 0.6
    discount_factor: float = 0.98
    gae_lambda: float = 0.95
    clip_range: float = 0.2

    # Gradient
    look_ahead: int = 25
    simulator_episode_count: int = 4

    # World model
    practice_episode_count: int = 2
    policy_batch_size: int = 64
    policy_update_count: int = 60
    world_model_learning_rate: float = 0.001
    world_model_update_count: int = 300
    world_model_batch_size: int = 256
