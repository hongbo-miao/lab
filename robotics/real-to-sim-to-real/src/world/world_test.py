import numpy as np
import pytest
from world.drake_world import DrakeWorld
from world.mujoco_world import MujocoWorld
from world.types.physics import Physics
from world.types.world import World


def slide_puck(world: World) -> float:
    world.reset(np.array([[np.pi, 0, 0]]), np.zeros((1, 2)), np.array([[1.0, 0.0]]))
    for _ in range(25):
        world.step(np.zeros((1, 3)))
    return world.puck_positions[0, 0]


class TestWorld:
    def test_puck_slides_equally_far_in_both_simulators(self) -> None:
        physics = Physics(friction=0.2)
        expected_m = 1 / (2 * 0.2 * 9.81)

        assert slide_puck(DrakeWorld(physics, count=1)) == pytest.approx(
            expected_m,
            rel=0.02,
        )
        with MujocoWorld([physics], thread_count=0) as world:
            assert slide_puck(world) == pytest.approx(expected_m, rel=0.02)
