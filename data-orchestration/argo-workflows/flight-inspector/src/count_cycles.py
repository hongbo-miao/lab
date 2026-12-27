"""The same algorithm as the Rust cycle-counter, to compare the speed."""

import logging
import sys
import time
from itertools import pairwise
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

SAMPLES_PER_FLIGHT = 360_000


def count_cycles(samples: list[float]) -> list[tuple[float, float]]:
    """Return a (range, count) pair for each cycle, with the rainflow method."""
    cycles: list[tuple[float, float]] = []
    points: list[float] = []
    for sample in samples:
        if len(points) >= 2:
            if (points[-1] - points[-2]) * (sample - points[-1]) >= 0:
                points.pop()
            else:
                close_cycles(points, cycles)
        if not points or points[-1] != sample:
            points.append(sample)
    close_cycles(points, cycles)
    cycles.extend((abs(after - before), 0.5) for before, after in pairwise(points))
    return cycles


def close_cycles(points: list[float], cycles: list[tuple[float, float]]) -> None:
    while len(points) >= 3:
        previous_range = abs(points[-2] - points[-3])
        if abs(points[-1] - points[-2]) < previous_range:
            break
        if len(points) == 3:
            cycles.append((previous_range, 0.5))
            del points[0]
        else:
            cycles.append((previous_range, 1.0))
            del points[-3:-1]


def main(recording_path: Path) -> None:
    start = time.perf_counter()
    recording = np.fromfile(recording_path, dtype="<f4")
    for flight in recording.reshape(-1, SAMPLES_PER_FLIGHT):
        count_cycles(flight.tolist())
    logger.info(
        f"Python: {recording.size} samples in {time.perf_counter() - start:.2f} s",
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main(Path(sys.argv[1]))
