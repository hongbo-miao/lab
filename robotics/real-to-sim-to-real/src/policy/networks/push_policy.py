import numpy as np
import torch
from task.push_task import ACTION_SIZE, OBSERVATION_SIZE
from torch import nn

HIDDEN_SIZE = 64


class PushPolicy(nn.Module):
    """Turn what the robot knows into how to move the hand."""

    def __init__(self) -> None:
        super().__init__()
        self.actor = create_network(ACTION_SIZE)
        # Guesses how well the push will end. Only used in training
        self.critic = create_network(1)
        self.log_deviations = nn.Parameter(torch.full((ACTION_SIZE,), -0.7))

    def get_distribution(
        self,
        observations: torch.Tensor,
    ) -> torch.distributions.Normal:
        return torch.distributions.Normal(
            self.actor(observations),
            self.log_deviations.exp(),
        )

    @torch.inference_mode()
    def act(self, observations: np.ndarray) -> np.ndarray:
        return self.actor(torch.from_numpy(observations)).numpy()


def create_network(output_size: int) -> nn.Sequential:
    network = nn.Sequential(
        nn.Linear(OBSERVATION_SIZE, HIDDEN_SIZE),
        nn.Tanh(),
        nn.Linear(HIDDEN_SIZE, HIDDEN_SIZE),
        nn.Tanh(),
        nn.Linear(HIDDEN_SIZE, output_size),
    )
    with torch.no_grad():
        # Start with small actions
        network[-1].weight.mul_(0.01)
        network[-1].bias.zero_()
    return network
