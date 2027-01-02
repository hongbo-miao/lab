import logging

import torch
from copy_task import run_inference_tests, run_toy_example

logger = logging.getLogger(__name__)


def main() -> None:
    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else "mps"
        if torch.backends.mps.is_available()
        else "cpu",
    )

    logger.info("Using device: %s", device)

    # Run inference tests
    run_inference_tests()

    # Run toy examples
    logger.info("--- Running Toy Example (Pre-Norm) ---")
    run_toy_example(num_epochs=20, pre_norm=True, device=device)
    logger.info("\n%s\n", "=" * 50)

    logger.info("--- Running Toy Example (Post-Norm) ---")
    run_toy_example(num_epochs=30, pre_norm=False, device=device)
    logger.info("\n%s\n", "=" * 50)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s",
    )
    main()
