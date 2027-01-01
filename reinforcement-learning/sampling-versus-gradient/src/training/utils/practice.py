import torch
from environment.types.task import Task
from environment.utils.create_start_states import create_start_states
from environment.utils.is_failed import is_failed
from environment.utils.move_cart_pole import move_cart_pole
from network.policy_network import PolicyNetwork
from training.types.memory import Memory
from training.types.training_config import TrainingConfig


@torch.no_grad()
def practice(
    policy: PolicyNetwork,
    task: Task,
    config: TrainingConfig,
    noise_scale: float,
) -> Memory:
    """Push the real cart with some smooth random noise, and remember what happened."""
    episode_count = config.imagination_episode_count
    states = create_start_states(task, episode_count)
    noise = torch.zeros(episode_count, 1)
    steps = []
    for _ in range(config.episode_length):
        noise = 0.8 * noise + noise_scale * torch.randn(episode_count, 1)
        actions = (policy(states) + noise).clamp(-1, 1)
        next_states = move_cart_pole(states, actions)
        steps.append((states, actions, next_states))
        states = torch.where(
            is_failed(task, next_states)[:, None],
            create_start_states(task, episode_count),
            next_states,
        )
    return Memory(*(torch.cat(tensors) for tensors in zip(*steps, strict=True)))
