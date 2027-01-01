from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class Scene:
    """One clip of the video, with the states of one cart for each method."""

    title: str
    states_by_method: dict[str, torch.Tensor]
