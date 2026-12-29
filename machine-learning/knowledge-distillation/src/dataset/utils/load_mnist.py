from pathlib import Path

import torch
from dataset.types.digit_dataset import DigitDataset
from torchvision.datasets import MNIST


def load_mnist(
    directory: Path,
    device: torch.device,
    *,
    is_training: bool,
) -> DigitDataset:
    mnist = MNIST(directory, train=is_training, download=True)
    return DigitDataset(
        images=(mnist.data.unsqueeze(1).float() / 255).to(device),
        labels=mnist.targets.to(device),
    )
