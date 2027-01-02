import logging
from collections import UserDict

import torch
from model.attention import create_causal_mask
from torch import Tensor

logger = logging.getLogger(__name__)


class Batch(UserDict):
    """Batch object for training with source, target, and masks."""

    def __init__(self, src: Tensor, tgt: Tensor | None, pad: int) -> None:
        self.data = {}
        self.data["src"] = src
        self.data["source_mask"] = (src != pad).unsqueeze(-2)

        if tgt is not None:
            self.data["tgt"] = tgt[:, :-1]
            self.data["target_y"] = tgt[:, 1:]
            self.data["target_mask"] = self.make_std_mask(self.data["tgt"], pad)
            self.data["num_tokens"] = (self.data["target_y"] != pad).data.sum()

        super().__init__(self.data)

    @staticmethod
    def make_std_mask(tgt: Tensor, pad: int) -> Tensor:
        """Create a mask to hide padding and future words."""
        target_mask = (tgt != pad).unsqueeze(-2)
        return target_mask & create_causal_mask(tgt.size(-1)).type_as(target_mask.data)

    def __getitem__(self, key: str) -> Tensor:
        if isinstance(key, str):
            return self.data[key]
        message = "Invalid key. Only string keys are available"
        raise KeyError(message)

    def __getattr__(self, item: str) -> Tensor:
        try:
            return self.data[item]
        except KeyError:
            message = f"Attribute {item} not found"
            raise AttributeError(message) from None

    def to(self, device: str | torch.device) -> "Batch":
        """Move batch to specified device."""
        if isinstance(device, str | int | torch.device):
            self.data = {
                k: v.to(device=device) if isinstance(v, torch.Tensor) else v
                for k, v in self.data.items()
            }
        else:
            logger.info(
                "Warning: Attempting to cast a Batch to type %s. This is not supported.",
                device,
            )
        return self
