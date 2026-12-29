from dataclasses import dataclass

import torch


@dataclass(frozen=True)
class DigitDataset:
    images: torch.Tensor
    labels: torch.Tensor

    def without_digit(self, digit: int) -> "DigitDataset":
        is_kept = self.labels != digit
        return DigitDataset(self.images[is_kept], self.labels[is_kept])
