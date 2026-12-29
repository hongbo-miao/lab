from pathlib import Path
from tempfile import mkdtemp

import isaaclab.sim as sim_utils
import torch
import warp as wp
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg, AssetBaseCfg, RigidObjectCfg
from isaaclab.scene import InteractiveScene, InteractiveSceneCfg
from isaaclab.sim import SimulationCfg, SimulationContext
from isaaclab.utils import configclass
from isaaclab_ov import tensor_types
from isaaclab_ov.physics import OvPhysxCfg
from world.constants.scene import (
    ARMATURES,
    COMMANDS_PER_SECOND,
    PUCK_CENTER_HEIGHT_M,
)
from world.types.conditions import Conditions
from world.utils.create_scene_usd import create_puck_usd, create_robot_usd

JOINT_NAMES = ["shoulder", "elbow", "wrist"]
WRIST_GAIN_SCALE = 0.1
STEPS_PER_COMMAND = 8


def create_simulation_config(device: str) -> SimulationCfg:
    return SimulationCfg(
        dt=1 / COMMANDS_PER_SECOND / STEPS_PER_COMMAND,
        device=device,
        physics=OvPhysxCfg(bounce_threshold_velocity=0.2),
        logging_level="INFO",
        save_logs_to_file=False,
    )


def create_scene_config(count: int, directory: Path) -> InteractiveSceneCfg:
    create_robot_usd(directory / "robot.usda")
    create_puck_usd(directory / "puck.usda")

    @configclass
    class TableSceneCfg(InteractiveSceneCfg):
        table = AssetBaseCfg(
            prim_path="{ENV_REGEX_NS}/Table",
            spawn=sim_utils.CuboidCfg(
                size=(2.4, 1.6, 0.1),
                collision_props=sim_utils.CollisionPropertiesCfg(),
                physics_material=sim_utils.RigidBodyMaterialCfg(
                    static_friction=1,
                    dynamic_friction=1,
                    # The friction of a contact is then the one of the puck
                    friction_combine_mode="multiply",
                ),
            ),
            init_state=AssetBaseCfg.InitialStateCfg(pos=(0.9, 0, -0.05)),
        )
        robot = ArticulationCfg(
            prim_path="{ENV_REGEX_NS}/Robot",
            spawn=sim_utils.UsdFileCfg(usd_path=str(directory / "robot.usda")),
            actuators={
                "motors": ImplicitActuatorCfg(
                    joint_names_expr=JOINT_NAMES,
                    stiffness=0,
                    damping=1,
                    armature=dict(zip(JOINT_NAMES, ARMATURES, strict=True)),
                ),
            },
        )
        puck = RigidObjectCfg(
            prim_path="{ENV_REGEX_NS}/Puck",
            spawn=sim_utils.UsdFileCfg(usd_path=str(directory / "puck.usda")),
            init_state=RigidObjectCfg.InitialStateCfg(
                pos=(0.4, 0, PUCK_CENTER_HEIGHT_M),
            ),
        )

    return TableSceneCfg(num_envs=count, env_spacing=3)


class IsaacWorld:
    """Thousands of tables in Isaac Lab, where the friction is measured and the robot practices."""

    def __init__(self, count: int, config: SimulationCfg) -> None:
        self.count = count
        self.simulation = SimulationContext(config)
        self.device = self.simulation.device
        self.scene = InteractiveScene(create_scene_config(count, Path(mkdtemp())))
        self.simulation.reset()
        self.robot = self.scene["robot"]
        self.puck = self.scene["puck"]
        self.joint_ids, _ = self.robot.find_joints(JOINT_NAMES, preserve_order=True)
        self.default_puck_mass_kg = self.puck.data.body_mass.torch.clone()
        self.default_puck_inertia = self.puck.data.body_inertia.torch.clone()
        self._read_state()

    def apply_conditions(self, conditions: Conditions) -> None:
        view = self.puck.root_view
        material_type = tensor_types.RIGID_BODY_SHAPE_FRICTION_AND_RESTITUTION
        materials = wp.to_torch(view.get_attribute(material_type)).clone()
        # Static and dynamic friction of each shape
        materials[..., :2] = conditions.friction.to(materials.device)[:, None, None]
        materials[..., 2] = 0
        view.set_attribute(material_type, wp.from_torch(materials.contiguous()))

        masses_kg = conditions.puck_mass_kg.to(self.device)[:, None]
        self.puck.set_masses_index(masses=masses_kg)
        self.puck.set_inertias_index(
            inertias=self.default_puck_inertia
            * (masses_kg / self.default_puck_mass_kg)[..., None],
        )
        gains = conditions.motor_gain.to(self.device)[:, None] * torch.tensor(
            [1, 1, WRIST_GAIN_SCALE],
            device=self.device,
        )
        self.robot.write_joint_damping_to_sim_index(
            damping=gains,
            joint_ids=self.joint_ids,
        )

    def reset(
        self,
        joint_positions: torch.Tensor,
        puck_positions: torch.Tensor,
        puck_velocities: torch.Tensor,
    ) -> None:
        self.scene.reset()
        self.robot.write_joint_position_to_sim_index(
            position=joint_positions.float().contiguous(),
            joint_ids=self.joint_ids,
        )
        self.robot.write_joint_velocity_to_sim_index(
            velocity=torch.zeros_like(joint_positions).float(),
            joint_ids=self.joint_ids,
        )
        poses = torch.zeros((self.count, 7), device=self.device)
        poses[:, :3] = self.scene.env_origins
        poses[:, :2] += puck_positions
        poses[:, 2] += PUCK_CENTER_HEIGHT_M
        # No rotation, as x, y, z, w
        poses[:, 6] = 1
        velocities = torch.zeros((self.count, 6), device=self.device)
        velocities[:, :2] = puck_velocities
        self.puck.write_root_pose_to_sim_index(root_pose=poses)
        self.puck.write_root_velocity_to_sim_index(root_velocity=velocities)
        self._read_state()

    def step(self, joint_speeds: torch.Tensor) -> None:
        self.robot.set_joint_velocity_target_index(
            target=joint_speeds.float().contiguous(),
            joint_ids=self.joint_ids,
        )
        for _ in range(STEPS_PER_COMMAND):
            self.scene.write_data_to_sim()
            self.simulation.step(render=False)
            self.scene.update(self.simulation.get_physics_dt())
        self._read_state()

    def _read_state(self) -> None:
        self.joint_positions = self.robot.data.joint_pos.torch[:, self.joint_ids]
        self.joint_velocities = self.robot.data.joint_vel.torch[:, self.joint_ids]
        self.puck_positions = (
            self.puck.data.root_pos_w.torch - self.scene.env_origins
        )[:, :2]
