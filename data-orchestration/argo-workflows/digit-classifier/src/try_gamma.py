import argparse
import json
import logging
from pathlib import Path

import numpy as np
from sklearn.svm import SVC

logger = logging.getLogger(__name__)


def main(digits_path: Path, gamma: float, result_path: Path) -> None:
    digits = np.load(digits_path)
    model = SVC(gamma=gamma).fit(digits["train_images"], digits["train_labels"])
    accuracy = float(
        model.score(digits["validation_images"], digits["validation_labels"]),
    )
    logger.info(f"gamma {gamma}: {accuracy:.1%} on validation data")
    result_path.write_text(json.dumps({"gamma": gamma, "accuracy": accuracy}))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--digits-path", type=Path, required=True)
    parser.add_argument("--gamma", type=float, required=True)
    parser.add_argument("--result-path", type=Path, required=True)
    arguments = parser.parse_args()
    main(arguments.digits_path, arguments.gamma, arguments.result_path)
