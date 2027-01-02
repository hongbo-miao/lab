import numpy as np
import pytest
from world.utils.measure_errors import measure_angle_errors


class TestMeasureAngleErrors:
    @pytest.mark.parametrize(
        ("box_degrees", "target_degrees", "expected"),
        [(0, 180, 0), (170, -5, 5), (0, 90, 90), (30, 20, 10)],
    )
    def test_half_a_turn_looks_the_same(
        self,
        box_degrees: float,
        target_degrees: float,
        expected: float,
    ) -> None:
        box = np.array([0, 0, np.radians(box_degrees)])
        target = np.array([0, 0, np.radians(target_degrees)])

        assert np.degrees(measure_angle_errors(box, target)) == pytest.approx(expected)
