import numpy as np
import pytest
from evaluation.utils.score_fold import score_fold
from simulation.utils.create_model import TOWEL_SIZE_M, VERTICES_PER_SIDE


def create_flat_towel() -> np.ndarray:
    positions = np.linspace(0, TOWEL_SIZE_M, VERTICES_PER_SIDE)
    rows, columns = np.meshgrid(positions, positions, indexing="ij")
    return np.stack([rows, columns, np.zeros_like(rows)], axis=-1)


class TestScoreFold:
    def test_flat_towel_is_not_folded(self) -> None:
        score = score_fold(create_flat_towel())

        assert score.corner_gap_m == pytest.approx(TOWEL_SIZE_M * np.sqrt(2))
        assert score.area_ratio == pytest.approx(1, abs=0.06)
        assert not score.is_folded

    def test_perfect_fold_covers_half_of_the_area(self) -> None:
        vertices = create_flat_towel()
        rows, columns = vertices[..., 0], vertices[..., 1]
        # Mirror one half at the diagonal between the other two corners
        is_moved = rows + columns < TOWEL_SIZE_M
        vertices[is_moved, :2] = TOWEL_SIZE_M - vertices[is_moved][:, [1, 0]]

        score = score_fold(vertices)

        assert score.corner_gap_m == pytest.approx(0)
        assert score.area_ratio == pytest.approx(0.5, abs=0.06)
        assert score.is_folded
