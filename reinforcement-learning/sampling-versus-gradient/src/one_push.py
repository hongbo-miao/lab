import logging

import torch

logger = logging.getLogger(__name__)

TARGET = 6.0
SLIDE_PER_PUSH = 2.0
STEP_COUNT = 5


def slide(push: torch.Tensor) -> torch.Tensor:
    """Act as the simulator: a box slides 2 meters for each unit of push."""
    return SLIDE_PER_PUSH * push


def calculate_cost(distance: torch.Tensor) -> torch.Tensor:
    return (distance - TARGET) ** 2


def learn_by_sampling(push: torch.Tensor) -> torch.Tensor:
    """Sample 8 random changes, and keep the best if it helped."""
    samples = torch.cat([push.view(1), push + torch.randn(8)])
    return samples[calculate_cost(slide(samples)).argmin()]


def learn_from_gradient(push: torch.Tensor, slide_per_push: float) -> torch.Tensor:
    """Take the slope of the cost, 2 (distance - target) x slide per push."""
    gradient = 2 * (slide(push) - TARGET) * slide_per_push
    return push - 0.1 * gradient


def main() -> None:
    torch.manual_seed(1)
    # Two pushes are enough to guess the physics, but the measurement is a bit off
    pushes = torch.tensor([1.0, 2.0])
    distances = slide(pushes) + torch.tensor([0.1, -0.1])
    learned_slide_per_push = (distances[1] - distances[0]).item()
    logger.info(f"Simulator: {SLIDE_PER_PUSH:.1f} meters per push")
    logger.info(f"World model: {learned_slide_per_push:.1f} meters per push")

    for name, learn in {
        "Sampling": learn_by_sampling,
        "Gradient (differentiable simulator)": lambda push: learn_from_gradient(
            push,
            SLIDE_PER_PUSH,
        ),
        "Gradient (world model)": lambda push: learn_from_gradient(
            push,
            learned_slide_per_push,
        ),
    }.items():
        push = torch.tensor(0.0)
        distances_so_far = []
        for _ in range(STEP_COUNT):
            push = learn(push)
            distances_so_far.append(f"{slide(push).item():.2f}")
        logger.info(f"{name}: {' -> '.join(distances_so_far)} (target {TARGET:.0f})")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
