import numpy as np
import torch
from torch import nn
from training.utils.create_features import FEATURE_COUNT, create_features


def create_network(output_size: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(FEATURE_COUNT, 256),
        nn.ELU(),
        nn.Linear(256, 256),
        nn.ELU(),
        nn.Linear(256, output_size),
    )


class PolicyNetwork(nn.Module):
    """Choose the speeds of both joints."""

    def __init__(self, start_noise: float) -> None:
        super().__init__()
        self.layers = create_network(2)
        self.log_noise = nn.Parameter(torch.full((2,), start_noise).log())
        with torch.no_grad():
            self.layers[-1].weight.mul_(0.01)

    def forward(self, features: torch.Tensor) -> torch.distributions.Normal:
        return torch.distributions.Normal(self.layers(features), self.log_noise.exp())

    @torch.no_grad()
    def choose_actions(self, observations: np.ndarray) -> np.ndarray:
        return self.layers(create_features(observations)).numpy()
