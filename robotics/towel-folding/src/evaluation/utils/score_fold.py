import numpy as np
from evaluation.types.fold_score import FoldScore
from simulation.utils.create_model import TOWEL_SIZE_M

CELL_SIZE_M = 0.005


def score_fold(towel_vertices: np.ndarray) -> FoldScore:
    """Measure how well the left and right corners meet, and how much table is still covered."""
    return FoldScore(
        corner_gap_m=float(
            np.linalg.norm(towel_vertices[0, 0] - towel_vertices[-1, -1]),
        ),
        area_ratio=calculate_covered_area(towel_vertices[..., :2]) / TOWEL_SIZE_M**2,
    )


def calculate_covered_area(vertices: np.ndarray) -> float:
    """Fill the towel with points and count the small table cells that hold at least one."""
    weights = np.linspace(0, 1, 11)
    row_weights, column_weights = np.meshgrid(weights, weights, indexing="ij")
    points = (
        np.multiply.outer((1 - row_weights) * (1 - column_weights), vertices[:-1, :-1])
        + np.multiply.outer((1 - row_weights) * column_weights, vertices[:-1, 1:])
        + np.multiply.outer(row_weights * (1 - column_weights), vertices[1:, :-1])
        + np.multiply.outer(row_weights * column_weights, vertices[1:, 1:])
    )
    cells = np.floor(points.reshape(-1, 2) / CELL_SIZE_M).astype(int)
    return len(np.unique(cells, axis=0)) * CELL_SIZE_M**2
