from pathlib import Path

import matplotlib.pyplot as plt
from training.types.practice_update import PracticeUpdate


def save_learning_curve(updates: list[PracticeUpdate], path: Path) -> None:
    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    numbers = range(1, len(updates) + 1)
    for name, values in (
        ("Cube on the plate", [update.success_rate for update in updates]),
        ("Measured twice", [update.look_twice_rate for update in updates]),
    ):
        axes.plot(numbers, [100 * value for value in values], marker="o", label=name)
    axes.set(xlabel="Practice update", ylabel="Tries (%)", ylim=(0, 102))
    axes.grid(alpha=0.3)
    axes.legend()
    figure.savefig(path, dpi=150)
    plt.close(figure)
