import mujoco
import numpy as np
import pytest
from world.push_world import PushWorld
from world.types.conditions import Conditions


class TestPushWorld:
    def test_finger_is_where_mujoco_puts_it(self) -> None:
        conditions = Conditions(forearm_length_m=0.35)
        with PushWorld(conditions, count=2, seed=0) as world:
            world.step(np.ones((2, 2)))
            data = world.data[0]
            data.qpos = world.states[0, 1:10]
            mujoco.mj_kinematics(world.model, data)

            assert world.fingers[0] == pytest.approx(data.geom("finger").xpos[:2])

    def test_late_camera_shows_the_past(self) -> None:
        with PushWorld(Conditions(camera_delay_steps=2), count=1, seed=0) as world:
            places = []
            for _ in range(4):
                places.append(world.boxes[0])
                world.states[0, 3] += 0.01
                world.step(np.zeros((1, 2)))

            assert world.observe()[0, 2:5] == pytest.approx(places[2], abs=0.001)
