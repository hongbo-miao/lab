from collections.abc import Iterator

import torch
from environment.types.task import Task
from environment.utils.create_start_states import create_start_states
from environment.utils.is_failed import is_failed
from environment.utils.move_cart_pole import move_cart_pole
from network.policy_network import PolicyNetwork
from training.types.training_config import TrainingConfig
from training.utils.improve_policy_by_gradient import improve_policy_by_gradient


def learn_by_physics_gradient(
    policy: PolicyNetwork,
    task: Task,
    config: TrainingConfig,
) -> Iterator[int]:
    """Follow the gradient through the real physics. Yields the number of real steps."""
    optimizer = torch.optim.Adam(policy.parameters(), lr=config.policy_learning_rate)
    episode_count = config.physics_episode_count
    environment_step_count = 0
    while True:
        states = create_start_states(task, episode_count)
        for _ in range(config.episode_length // config.look_ahead):
            states = improve_policy_by_gradient(
                policy,
                optimizer,
                move_cart_pole,
                task,
                states,
                config,
            )
            states = torch.where(
                is_failed(task, states)[:, None],
                create_start_states(task, episode_count),
                states,
            )
            environment_step_count += episode_count * config.look_ahead
        yield environment_step_count
