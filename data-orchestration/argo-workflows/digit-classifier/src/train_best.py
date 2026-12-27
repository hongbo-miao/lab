import argparse
import json
import logging
from pathlib import Path

import joblib
import numpy as np
from sklearn.svm import SVC

logger = logging.getLogger(__name__)


def main(
    digits_path: Path,
    results: list[dict[str, float]],
    model_path: Path,
    accuracy_path: Path,
) -> None:
    gamma = max(results, key=lambda result: result["accuracy"])["gamma"]
    digits = np.load(digits_path)
    model = SVC(gamma=gamma).fit(
        np.concatenate([digits["train_images"], digits["validation_images"]]),
        np.concatenate([digits["train_labels"], digits["validation_labels"]]),
    )
    accuracy = model.score(digits["test_images"], digits["test_labels"])
    logger.info(f"Best gamma {gamma}: {accuracy:.1%} on test data")
    joblib.dump(model, model_path)
    accuracy_path.write_text(f"{accuracy:.4f}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--digits-path", type=Path, required=True)
    parser.add_argument("--results", type=json.loads, required=True)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--accuracy-path", type=Path, required=True)
    arguments = parser.parse_args()
    main(
        arguments.digits_path,
        arguments.results,
        arguments.model_path,
        arguments.accuracy_path,
    )
