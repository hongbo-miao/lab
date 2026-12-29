import mujoco
import numpy as np
from simulation.types.observation import Observation
from simulation.types.towel_placement import TowelPlacement
from simulation.utils.create_model import (
    POLICY_CAMERA,
    TABLE_CENTER_M,
    VERTICES_PER_SIDE,
    create_model,
)

COMMANDS_PER_SECOND = 10
IMAGE_SIZE = 96
MAX_FINGER_OPENING_M = 0.05
# x, y, z, yaw, finger opening
COMMAND_SIZE = 5
HOME_COMMAND = np.array([*TABLE_CENTER_M, 0.6, 0.0, MAX_FINGER_OPENING_M])

BASE_JOINT_POSITIONS = {
    "robot0:slide0": 0.4049,
    "robot0:slide1": 0.48,
    "robot0:slide2": 0.0,
}
GRIPPER_POINTS_DOWN = np.array([1.0, 0.0, 1.0, 0.0]) / np.sqrt(2)
GRIP_SITE = "robot0:grip"
# From the point between the fingertips to the body that is moved
GRIP_OFFSET_M = np.array([0.0, 0.0, 0.02])


class TowelSimulation:
    """A robot arm at a table with a towel. It takes a command and moves 0.1 seconds ahead."""

    def __init__(self, towel_placement: TowelPlacement) -> None:
        self.model = create_model(towel_placement)
        self.data = mujoco.MjData(self.model)
        self.renderers: dict[tuple[int, int], mujoco.Renderer] = {}
        self.steps_per_command = round(
            1 / COMMANDS_PER_SECOND / self.model.opt.timestep,
        )
        for joint_name, position in BASE_JOINT_POSITIONS.items():
            self.data.joint(joint_name).qpos[0] = position
        # The arm follows an invisible body, so nobody has to calculate joint angles
        self.model.eq_data[0, :11] = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1]
        mujoco.mj_forward(self.model, self.data)
        for _ in range(COMMANDS_PER_SECOND):
            self.step(HOME_COMMAND)

    def step(self, command: np.ndarray) -> None:
        x_m, y_m, z_m, yaw_rad, opening_m = command
        self.data.mocap_pos[0] = np.array([x_m, y_m, z_m]) + GRIP_OFFSET_M
        self.data.mocap_quat[0] = get_gripper_quaternion(yaw_rad)
        self.data.ctrl[:] = np.clip(opening_m, 0, MAX_FINGER_OPENING_M)
        mujoco.mj_step(self.model, self.data, self.steps_per_command)

    def observe(self) -> Observation:
        rotation = self.data.site(GRIP_SITE).xmat.reshape(3, 3)
        return Observation(
            image=self.render(POLICY_CAMERA, IMAGE_SIZE, IMAGE_SIZE),
            gripper_state=np.array(
                [
                    *self.data.site(GRIP_SITE).xpos,
                    # The fingers close along the second axis, which is the world's x axis at yaw 0
                    np.arctan2(-rotation[1, 1], -rotation[0, 1]),
                    self.data.joint("robot0:l_gripper_finger_joint").qpos[0],
                ],
                dtype=np.float32,
            ),
        )

    def render(self, camera: str, width: int, height: int) -> np.ndarray:
        if (width, height) not in self.renderers:
            self.renderers[width, height] = mujoco.Renderer(self.model, height, width)
        renderer = self.renderers[width, height]
        renderer.update_scene(self.data, camera)
        return renderer.render()

    def get_towel_vertices(self) -> np.ndarray:
        """Return the true (row, column, 3) positions. Only the script and the scoring use them."""
        return self.data.flexvert_xpos.reshape(
            VERTICES_PER_SIDE,
            VERTICES_PER_SIDE,
            3,
        ).copy()

    def close(self) -> None:
        for renderer in self.renderers.values():
            renderer.close()
        self.renderers.clear()


def get_gripper_quaternion(yaw_rad: float) -> np.ndarray:
    # At a yaw of 0, the fingers close along the x axis, across a corner that points sideways
    turn_rad = yaw_rad + np.pi / 2
    quaternion = np.zeros(4)
    mujoco.mju_mulQuat(
        quaternion,
        np.array([np.cos(turn_rad / 2), 0, 0, np.sin(turn_rad / 2)]),
        GRIPPER_POINTS_DOWN,
    )
    return quaternion
