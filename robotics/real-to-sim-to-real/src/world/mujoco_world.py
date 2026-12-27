import mujoco
import numpy as np
import torch
from mujoco.rollout import Rollout
from world.constants.scene import COMMANDS_PER_SECOND, PUCK_CENTER_HEIGHT_M
from world.types.conditions import Conditions
from world.utils.create_scene_xml import create_scene_xml

STATE_SPEC = mujoco.mjtState.mjSTATE_FULLPHYSICS
WRIST_GAIN_SCALE = 0.1


class MujocoWorld:
    """Plays the real world. Its physics is not the one that the robot has practiced with."""

    device = "cpu"

    def __init__(self, count: int, thread_count: int = 4) -> None:
        self.count = count
        scene_xml = create_scene_xml()
        self.models = [mujoco.MjModel.from_xml_string(scene_xml) for _ in range(count)]
        model = self.models[0]
        self.rollout = Rollout(nthread=thread_count)
        self.data = [mujoco.MjData(model) for _ in range(thread_count)]
        self.steps_per_command = round(1 / COMMANDS_PER_SECOND / model.opt.timestep)
        self.states = np.zeros((count, mujoco.mj_stateSize(model, STATE_SPEC)))
        # A state is the time, 3 joint angles, the puck's position and rotation, then the speeds
        states = torch.from_numpy(self.states)
        self.joint_positions = states[:, 1:4]
        self.puck_positions = states[:, 4:6]
        self.joint_velocities = states[:, 11:14]

    def apply_conditions(self, conditions: Conditions) -> None:
        for index, model in enumerate(self.models):
            friction = conditions.friction[index].item()
            for name in ("table", "foot_0", "foot_1", "foot_2", "foot_3"):
                model.geom(name).friction[0] = friction
            puck = model.body("puck")
            mass_scale = conditions.puck_mass_kg[index].item() / puck.mass[0]
            puck.mass[0] *= mass_scale
            puck.inertia[:] *= mass_scale
            gains = conditions.motor_gain[index].item() * np.array(
                [1, 1, WRIST_GAIN_SCALE],
            )
            model.actuator_gainprm[:, 0] = gains
            model.actuator_biasprm[:, 2] = -gains
            mujoco.mj_setConst(model, self.data[0])

    def reset(
        self,
        joint_positions: torch.Tensor,
        puck_positions: torch.Tensor,
        puck_velocities: torch.Tensor,
    ) -> None:
        self.states[:] = 0
        self.states[:, 1:4] = joint_positions
        self.states[:, 4:6] = puck_positions
        self.states[:, 6] = PUCK_CENTER_HEIGHT_M
        self.states[:, 7] = 1
        self.states[:, 14:16] = puck_velocities

    def step(self, joint_speeds: torch.Tensor) -> None:
        controls = np.repeat(
            joint_speeds.double().numpy()[:, None],
            self.steps_per_command,
            axis=1,
        )
        states, _ = self.rollout.rollout(self.models, self.data, self.states, controls)
        self.states[:] = states[:, -1]
