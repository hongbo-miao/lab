import logging

import numpy as np
from pydrake.multibody.parsing import Parser
from pydrake.multibody.plant import AddMultibodyPlant, MultibodyPlantConfig
from pydrake.multibody.tree import PdControllerGains
from pydrake.systems.analysis import Simulator
from pydrake.systems.framework import DiagramBuilder
from world.constants.scene import COMMANDS_PER_SECOND, PUCK_CENTER_HEIGHT_M
from world.types.physics import Physics
from world.utils.create_scene_xml import create_scene_xml

JOINT_NAMES = ("shoulder", "elbow", "wrist")


class DrakeWorld:
    """Plays the real world, with physics that nobody tells the robot."""

    def __init__(self, physics: Physics, count: int) -> None:
        self.count = count
        self.joint_positions = np.zeros((count, 3))
        self.joint_velocities = np.zeros((count, 3))
        self.puck_positions = np.zeros((count, 2))

        builder = DiagramBuilder()
        self.plant, _ = AddMultibodyPlant(
            MultibodyPlantConfig(
                time_step=0.001,
                contact_model="point",
                discrete_contact_approximation="lagged",
            ),
            builder,
        )
        # Drake warns about the parts for MuJoCo's renderer and solver
        logging.getLogger("drake").setLevel(logging.ERROR)
        (self.robot,) = Parser(self.plant).AddModelsFromString(
            create_scene_xml(physics),
            "xml",
        )
        for name, scale in zip(JOINT_NAMES, (1, 1, 0.1), strict=True):
            # Drake can't read the motors from the file
            self.plant.AddJointActuator(
                name,
                self.plant.GetJointByName(name),
            ).set_controller_gains(PdControllerGains(p=0, d=physics.motor_gain * scale))
        self.plant.Finalize()
        diagram = builder.Build()
        self.simulators = [Simulator(diagram) for _ in range(count)]
        self.contexts = [
            self.plant.GetMyMutableContextFromRoot(simulator.get_mutable_context())
            for simulator in self.simulators
        ]

    def reset(
        self,
        joint_positions: np.ndarray,
        puck_positions: np.ndarray,
        puck_velocities: np.ndarray,
    ) -> None:
        for index, (simulator, context) in enumerate(
            zip(self.simulators, self.contexts, strict=True),
        ):
            simulator.get_mutable_context().SetTime(0)
            self.plant.SetPositions(
                context,
                np.array(
                    [
                        *joint_positions[index],
                        *(1, 0, 0, 0),
                        *puck_positions[index],
                        PUCK_CENTER_HEIGHT_M,
                    ],
                ),
            )
            self.plant.SetVelocities(
                context,
                np.array([0, 0, 0, 0, 0, 0, *puck_velocities[index], 0]),
            )
            simulator.Initialize()
        self._read_state()

    def step(self, joint_speeds: np.ndarray) -> None:
        port = self.plant.get_desired_state_input_port(self.robot)
        for simulator, context, speeds in zip(
            self.simulators,
            self.contexts,
            joint_speeds,
            strict=True,
        ):
            port.FixValue(context, np.concatenate([np.zeros(3), speeds]))
            simulator.AdvanceTo(
                simulator.get_context().get_time() + 1 / COMMANDS_PER_SECOND,
            )
        self._read_state()

    def _read_state(self) -> None:
        for index, context in enumerate(self.contexts):
            positions = self.plant.GetPositions(context)
            self.joint_positions[index] = positions[:3]
            self.puck_positions[index] = positions[7:9]
            self.joint_velocities[index] = self.plant.GetVelocities(context)[:3]
