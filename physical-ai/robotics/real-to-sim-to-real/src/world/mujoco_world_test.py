import pytest
import torch
from world.mujoco_world import MujocoWorld
from world.utils.create_conditions import repeat_conditions


class TestMujocoWorld:
    @pytest.mark.parametrize("friction", [0.17, 0.35])
    def test_puck_slides_as_far_as_calculated(self, friction: float) -> None:
        world = MujocoWorld(count=2)
        world.apply_conditions(repeat_conditions(2, friction))
        world.reset(
            torch.tensor([[torch.pi, 0, 0]]).repeat(2, 1),
            torch.zeros((2, 2)),
            torch.tensor([[1.0, 0.0]]).repeat(2, 1),
        )

        for _ in range(25):
            world.step(torch.zeros((2, 3)))

        expected_m = 1 / (2 * friction * 9.81)
        assert world.puck_positions[:, 0].tolist() == pytest.approx(
            [expected_m] * 2,
            rel=0.02,
        )
