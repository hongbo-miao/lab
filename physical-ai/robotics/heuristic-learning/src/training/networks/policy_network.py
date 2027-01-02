from pathlib import Path

import numpy as np
import torch
from torch import nn
from training.utils.create_features import FEATURE_COUNT, create_features
from training.utils.create_joint_speeds import create_joint_speeds


def create_network(output_size: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Linear(FEATURE_COUNT, 128),
        nn.ELU(),
        nn.Linear(128, 128),
        nn.ELU(),
        nn.Linear(128, output_size),
    )


class PolicyNetwork(nn.Module):
    """Choose the speed of the finger, seen from the box."""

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
        finger_actions = self.layers(create_features(observations)).numpy()
        return create_joint_speeds(observations, finger_actions)


def load_policy(path: Path) -> PolicyNetwork:
    policy = PolicyNetwork(start_noise=1)
    policy.load_state_dict(torch.load(path, weights_only=True))
    return policy
