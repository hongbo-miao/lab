import argparse
import logging
from pathlib import Path

import numpy as np
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

logger = logging.getLogger(__name__)


def main(digits_path: Path) -> None:
    images, labels = load_digits(return_X_y=True)
    train_images, other_images, train_labels, other_labels = train_test_split(
        images,
        labels,
        test_size=0.4,
        random_state=42,
        stratify=labels,
    )
    validation_images, test_images, validation_labels, test_labels = train_test_split(
        other_images,
        other_labels,
        test_size=0.5,
        random_state=42,
        stratify=other_labels,
    )
    np.savez(
        digits_path,
        train_images=train_images,
        train_labels=train_labels,
        validation_images=validation_images,
        validation_labels=validation_labels,
        test_images=test_images,
        test_labels=test_labels,
    )
    logger.info(
        f"{len(train_labels)} train, {len(validation_labels)} validation, {len(test_labels)} test",
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--digits-path", type=Path, required=True)
    arguments = parser.parse_args()
    main(arguments.digits_path)
