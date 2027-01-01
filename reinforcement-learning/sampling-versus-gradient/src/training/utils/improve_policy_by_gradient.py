from collections.abc import Callable

import torch
from environment.types.task import Task
from environment.utils.calculate_rewards import calculate_rewards
from network.policy_network import PolicyNetwork
from torch import nn
from training.types.training_config import TrainingConfig


def improve_policy_by_gradient(
    policy: PolicyNetwork,
    optimizer: torch.optim.Optimizer,
    move: Callable[[torch.Tensor, torch.Tensor], torch.Tensor],
    task: Task,
    states: torch.Tensor,
    config: TrainingConfig,
) -> torch.Tensor:
    """Look ahead, then ask every step how the policy should have pushed instead."""
    reward = torch.zeros(())
    for _ in range(config.look_ahead):
        actions = policy(states)
        states = move(states, actions)
        reward = reward + calculate_rewards(task, states, actions).mean()
    optimizer.zero_grad()
    (-reward / config.look_ahead).backward()
    nn.utils.clip_grad_norm_(policy.parameters(), config.max_gradient_norm)
    optimizer.step()
    return states.detach()
