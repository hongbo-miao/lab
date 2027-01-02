import logging
from typing import Any

from torch.utils.data import DataLoader, Dataset
from torch.utils.data.distributed import DistributedSampler
from torchvision import datasets, transforms

logger = logging.getLogger(__name__)


def get_train_data_loader(
    batch_size: int,
    training_dir: str,
    **kwargs: Any,  # noqa: ANN401
) -> DataLoader:
    logger.info("Get train data loader")
    dataset: Dataset = datasets.MNIST(
        training_dir,
        train=True,
        transform=transforms.Compose(
            [transforms.ToTensor(), transforms.Normalize((0.1307,), (0.3081,))],
        ),
    )

    return DataLoader(
        dataset,
        batch_size=batch_size,
        sampler=DistributedSampler(dataset),
        **kwargs,
    )
