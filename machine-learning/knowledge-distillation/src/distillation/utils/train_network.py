from collections.abc import Callable

import torch
from torch import nn


def shift_images(images: torch.Tensor) -> torch.Tensor:
    row_shift, column_shift = torch.randint(-2, 3, (2,)).tolist()
    return torch.roll(images, (row_shift, column_shift), dims=(2, 3))


def train_network(
    network: nn.Module,
    images: torch.Tensor,
    calculate_loss: Callable[[torch.Tensor, torch.Tensor], torch.Tensor],
    step_count: int,
    batch_size: int,
    max_learning_rate: float,
    *,
    should_shift_images: bool = False,
) -> None:
    """Train with a loss that gets the logits and the indices of the images in the batch."""
    optimizer = torch.optim.Adam(network.parameters())
    scheduler = torch.optim.lr_scheduler.OneCycleLR(
        optimizer,
        max_lr=max_learning_rate,
        total_steps=step_count,
    )
    network.train()
    for _ in range(step_count):
        indices = torch.randint(len(images), (batch_size,), device=images.device)
        batch = images[indices]
        if should_shift_images:
            batch = shift_images(batch)
        loss = calculate_loss(network(batch), indices)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        scheduler.step()
    network.eval()
