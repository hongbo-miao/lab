import torch
from torch import nn


@torch.no_grad()
def predict_logits(network: nn.Module, images: torch.Tensor) -> torch.Tensor:
    network.eval()
    return torch.cat([network(batch) for batch in images.split(1000)])
