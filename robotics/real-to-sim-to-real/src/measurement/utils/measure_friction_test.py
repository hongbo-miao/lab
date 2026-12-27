import numpy as np
import pytest
from measurement.types.slide import Slide
from measurement.utils.measure_friction import measure_friction
from world.mujoco_world import MujocoWorld


class TestMeasureFriction:
    def test_finds_the_friction_of_a_calculated_slide(self) -> None:
        friction, speed_m_per_s = 0.2, 1.2
        deceleration = friction * 9.81
        times_s = np.arange(0, speed_m_per_s / deceleration, 1 / 30)
        distances_m = speed_m_per_s * times_s - deceleration * times_s**2 / 2

        assert measure_friction(
            Slide(times_s, distances_m),
            MujocoWorld(count=256),
        ) == pytest.approx(
            friction,
            abs=0.01,
        )
