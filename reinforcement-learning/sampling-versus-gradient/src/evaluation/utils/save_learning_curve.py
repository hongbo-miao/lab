from pathlib import Path

import matplotlib.pyplot as plt
from evaluation.types.learning_result import LearningResult
from evaluation.utils.method_colors import METHOD_COLORS


def save_learning_curve(results: list[LearningResult], output_path: Path) -> None:
    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for result in results:
        axis.plot(
            result.environment_step_counts,
            [100 * rate for rate in result.success_rates],
            color=METHOD_COLORS[result.method],
            linewidth=2,
            label=result.method,
        )
    axis.set_xscale("log")
    axis.set_xlabel("Simulator steps (one push each)")
    axis.set_ylabel("Poles balanced (%)")
    axis.grid(alpha=0.3)
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False)
    figure.savefig(output_path, dpi=150)
    plt.close(figure)
