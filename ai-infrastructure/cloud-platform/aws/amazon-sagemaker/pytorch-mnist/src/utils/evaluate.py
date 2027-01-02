import logging

import torch
import torch.nn.functional as F  # noqa: N812
from torch.nn import Module
from torch.utils.data import DataLoader

logger = logging.getLogger(__name__)


def evaluate(model: Module, test_loader: DataLoader, device: torch.device) -> None:
    model.eval()
    test_loss = 0.0
    correct = 0
    with torch.no_grad():
        for data, target in test_loader:
            device_data, device_target = data.to(device), target.to(device)
            output = model(device_data)
            test_loss += F.nll_loss(output, device_target, reduction="sum").item()
            correct += (output.argmax(dim=1) == device_target).sum().item()

    sample_count = len(test_loader.dataset)
    logger.info(
        f"Test set: Average loss: {test_loss / sample_count:.4f}, Accuracy: {correct}/{sample_count} ({100.0 * correct / sample_count:.0f}%)",
    )
