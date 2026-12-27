from types import TracebackType
from typing import Self

import mujoco
import numpy as np
from mujoco.rollout import Rollout
from world.constants.scene import COMMANDS_PER_SECOND, PUCK_CENTER_HEIGHT_M
from world.types.physics import Physics
from world.utils.create_scene_xml import create_scene_xml

STATE_SPEC = mujoco.mjtState.mjSTATE_FULLPHYSICS


class MujocoWorld:
    """The simulator where the friction is measured and the robot practices."""

    def __init__(self, physics: list[Physics], thread_count: int) -> None:
        self.count = len(physics)
        self.models = [
            mujoco.MjModel.from_xml_string(create_scene_xml(item)) for item in physics
        ]
        model = self.models[0]
        self.rollout = Rollout(nthread=thread_count)
        self.data = [mujoco.MjData(model) for _ in range(max(thread_count, 1))]
        self.steps_per_command = round(1 / COMMANDS_PER_SECOND / model.opt.timestep)
        self.states = np.zeros((self.count, mujoco.mj_stateSize(model, STATE_SPEC)))
        # A state is the time, 3 joint angles, the puck's position and rotation, then the speeds
        self.joint_positions = self.states[:, 1:4]
        self.puck_positions = self.states[:, 4:6]
        self.joint_velocities = self.states[:, 11:14]

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exception_type: type[BaseException] | None,
        exception: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.rollout.close()

    def reset(
        self,
        joint_positions: np.ndarray,
        puck_positions: np.ndarray,
        puck_velocities: np.ndarray,
    ) -> None:
        self.states[:] = 0
        self.states[:, 1:4] = joint_positions
        self.states[:, 4:6] = puck_positions
        self.states[:, 6] = PUCK_CENTER_HEIGHT_M
        self.states[:, 7] = 1
        self.states[:, 14:16] = puck_velocities

    def step(self, joint_speeds: np.ndarray) -> None:
        controls = np.repeat(joint_speeds[:, None], self.steps_per_command, axis=1)
        states, _ = self.rollout.rollout(self.models, self.data, self.states, controls)
        self.states[:] = states[:, -1]
