import logging
from pathlib import Path

import torch
from torch.nn import Module

logger = logging.getLogger(__name__)


def save_model(model: Module, model_dir_path: Path) -> None:
    logger.info("Save the model.")
    model_dir_path.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), model_dir_path / "model.pth")
