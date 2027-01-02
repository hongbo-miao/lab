import math
from typing import TYPE_CHECKING

import mujoco
import numpy as np
from robot.constants import (
    CUBE_HALF_SIZE_M,
    FINGER_JOINTS,
    HAND_JOINTS,
    HOME_POSITION,
    MAX_FINGER_OPENING_M,
    MAX_STEPS,
    PHYSICS_STEPS_PER_CONTROL_STEP,
    PLATE_HALF_HEIGHT_M,
    PLATE_RADIUS_M,
)
from robot.types.scene import Scene
from robot.utils.build_scene_xml import build_scene_xml

if TYPE_CHECKING:
    from collections.abc import Callable


class EpisodeOverError(Exception):
    pass


class Simulator:
    """A floating gripper above a table in MuJoCo."""

    def __init__(self, scene: Scene, max_steps: int = MAX_STEPS) -> None:
        self.model = mujoco.MjModel.from_xml_string(build_scene_xml(scene))
        self.data = mujoco.MjData(self.model)
        self.target = f"{scene.target_color} cube"
        self.max_steps = max_steps
        self.steps = 0
        self.success = False
        self.on_step: Callable[[], None] | None = None
        start = (*HOME_POSITION, 0.0, MAX_FINGER_OPENING_M, MAX_FINGER_OPENING_M)
        for name, value in zip((*HAND_JOINTS, *FINGER_JOINTS), start, strict=True):
            self.data.joint(name).qpos[0] = value
        self.data.ctrl[:] = start
        mujoco.mj_step(self.model, self.data, nstep=50)

    @property
    def over(self) -> bool:
        return self.success or self.steps >= self.max_steps

    def step(self) -> None:
        if self.over:
            raise EpisodeOverError
        mujoco.mj_step(self.model, self.data, nstep=PHYSICS_STEPS_PER_CONTROL_STEP)
        self.steps += 1
        self.success = self._is_target_on_plate()
        if self.on_step:
            self.on_step()

    def position(self, body: str) -> np.ndarray:
        return self.data.body(body).xpos.copy()

    def yaw(self, body: str) -> float:
        """Return the heading in degrees. A cube looks the same every 90 degrees."""
        rotation = self.data.body(body).xmat.reshape(3, 3)
        heading = math.degrees(math.atan2(rotation[1, 0], rotation[0, 0]))
        return (heading + 45) % 90 - 45

    @property
    def hand_position(self) -> np.ndarray:
        return np.array([self.joint(name) for name in HAND_JOINTS[:3]])

    def joint(self, name: str) -> float:
        return float(self.data.joint(name).qpos[0])

    @property
    def finger_gap(self) -> float:
        return sum(self.joint(name) for name in FINGER_JOINTS)

    def _is_target_on_plate(self) -> bool:
        cube = self.position(self.target)
        plate = self.position("plate")
        resting_height = 2 * PLATE_HALF_HEIGHT_M + CUBE_HALF_SIZE_M
        return bool(
            np.linalg.norm(cube[:2] - plate[:2]) < PLATE_RADIUS_M - 0.01
            and abs(cube[2] - resting_height) < 0.006
            and not self._is_touching_finger(),
        )

    def _is_touching_finger(self) -> bool:
        target_id = self.model.body(self.target).id
        finger_ids = {self.model.body(name).id for name in FINGER_JOINTS}
        for contact in self.data.contact[: self.data.ncon]:
            bodies = {
                int(self.model.geom_bodyid[contact.geom1]),
                int(self.model.geom_bodyid[contact.geom2]),
            }
            if target_id in bodies and bodies & finger_ids:
                return True
        return False
