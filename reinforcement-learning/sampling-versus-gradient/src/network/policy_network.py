import torch
from environment.utils.observe import observe
from network.utils.create_network import create_network
from torch import nn


class PolicyNetwork(nn.Module):
    """Choose a push between -1 (left) and 1 (right)."""

    def __init__(self) -> None:
        super().__init__()
        self.layers = create_network(5, 1, hidden_size=64)

    def forward(self, states: torch.Tensor) -> torch.Tensor:
        return torch.tanh(self.layers(observe(states)))
