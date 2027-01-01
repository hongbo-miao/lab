import torch
from environment.utils.observe import observe
from network.utils.create_network import create_network
from torch import nn


class WorldModel(nn.Module):
    """Guess the next state, without knowing any physics."""

    change_scale: torch.Tensor

    def __init__(self) -> None:
        super().__init__()
        self.layers = create_network(6, 4, hidden_size=128)
        self.register_buffer("change_scale", torch.ones(4))

    def forward(self, states: torch.Tensor, actions: torch.Tensor) -> torch.Tensor:
        return states + self.change_scale * self.predict_scaled_changes(states, actions)

    def predict_scaled_changes(
        self,
        states: torch.Tensor,
        actions: torch.Tensor,
    ) -> torch.Tensor:
        return self.layers(torch.cat([observe(states), actions], dim=-1))
