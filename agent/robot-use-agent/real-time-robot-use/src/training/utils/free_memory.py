import torch


def free_memory() -> None:
    """Give unused memory back, as an Apple silicon GPU keeps some for every length of text."""
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()
