import csv
import logging
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


def load_flights(cycles_directory: Path) -> list[dict[str, str]]:
    flights = []
    for path in sorted(cycles_directory.glob("*.csv")):
        with path.open() as file:
            flights.extend(csv.DictReader(file))
    return flights


def main(cycles_directory: Path, chart_path: Path, inspection_count: int) -> list[str]:
    flights = load_flights(cycles_directory)
    maximum_ranges = np.array([float(flight["maximum_range"]) for flight in flights])
    damages = np.array([float(flight["damage"]) for flight in flights])
    features = StandardScaler().fit_transform(
        np.column_stack([np.log(maximum_ranges), np.log(damages)]),
    )
    scores = IsolationForest(random_state=42).fit(features).score_samples(features)

    # The lowest scores are the most unusual
    unusual_indices = np.argsort(scores)[:inspection_count]
    names = [
        f"aircraft {flights[index]['aircraft']}, flight {flights[index]['flight']}"
        for index in unusual_indices
    ]
    logger.info(f"Inspect these {inspection_count} of {len(flights)} flights first:")
    for index, name in zip(unusual_indices, names, strict=True):
        logger.info(
            f"  {name}: largest stress range {maximum_ranges[index]:.0f} MPa, "
            f"damage {damages[index] / np.median(damages):.1f}x the usual",
        )

    figure, axes = plt.subplots(figsize=(8, 5), layout="constrained")
    axes.scatter(maximum_ranges, damages, color="tab:gray", alpha=0.5)
    axes.scatter(
        maximum_ranges[unusual_indices],
        damages[unusual_indices],
        color="tab:red",
        label="Inspect first",
    )
    axes.set(
        xlabel="Largest stress range (MPa)",
        ylabel="Damage (relative)",
        yscale="log",
        title=f"{len(flights)} flights",
    )
    axes.legend()
    figure.savefig(chart_path)
    return names


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
