import torch
from torch import nn


class RankingNetwork(nn.Module):
    """Weigh many clues about one candidate movie into one score."""

    def __init__(self, feature_count: int, dimension: int = 32) -> None:
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(feature_count, dimension),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(dimension, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.layers(features).squeeze(-1)
