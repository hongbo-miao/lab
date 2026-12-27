from typing import Protocol

import torch


class Retriever(Protocol):
    def score_movies(self, histories: list[torch.Tensor]) -> torch.Tensor:
        """Score every movie for every history. Higher means more likely to be next."""
        ...
