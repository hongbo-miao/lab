from collections.abc import Callable

import numpy as np
from robot.utils.arm_kinematics import (
    calculate_hand_positions,
    calculate_joint_positions,
    calculate_joint_speeds,
)
from task.types.camera import Camera
from world.constants.scene import COMMANDS_PER_SECOND
from world.types.world import World

PUSH_STEP_COUNT = 25
# After the push, the arm stands still until the puck has stopped
WAIT_STEP_COUNT = 50
OBSERVATION_SIZE = 14
ACTION_SIZE = 2

MAX_ACCELERATION_M_PER_S2 = 10.0
MAX_SPEED_M_PER_S = 2.5
MAX_SIDE_SPEED_M_PER_S = 0.5
MAX_HAND_DISTANCE_M = 0.7
START_GAP_M = 0.08

SECONDS_PER_COMMAND = 1 / COMMANDS_PER_SECOND


class PushTask:
    """Push the puck so that it stops on a target that the arm can't reach."""

    def __init__(
        self,
        world: World,
        cameras: list[Camera],
        random_generator: np.random.Generator,
    ) -> None:
        self.world = world
        self.random_generator = random_generator
        self.noises_m = np.array([[camera.noise_m] for camera in cameras])
        self.delays = np.array([camera.delay_steps for camera in cameras])

    def reset(self) -> np.ndarray:
        """Put the puck and the target in new places, and the hand behind the puck."""
        count = self.world.count
        uniform = self.random_generator.uniform
        starts = uniform((0.32, -0.08), (0.4, 0.08), (count, 2))
        distances = uniform(1.0, 1.5, count)
        angles = uniform(-0.35, 0.35, count)
        self.targets = distances[:, None] * np.stack(
            [np.cos(angles), np.sin(angles)],
            axis=1,
        )
        differences = self.targets - starts
        self.yaws_rad = np.arctan2(differences[:, 1], differences[:, 0])
        forward = np.stack([np.cos(self.yaws_rad), np.sin(self.yaws_rad)], axis=1)
        side = np.stack([-forward[:, 1], forward[:, 0]], axis=1)
        # From table directions to "towards the target" and "to the side"
        self.rotations = np.stack([forward, side], axis=1)
        self.world.reset(
            calculate_joint_positions(starts - START_GAP_M * forward, self.yaws_rad),
            starts,
            np.zeros((count, 2)),
        )
        self.hand_commands = np.zeros((count, 2))
        self.step_index = 0
        first_look = self._look()
        self.looks = [first_look] * (3 + self.delays.max())
        return self._observe()

    def step(self, actions: np.ndarray) -> np.ndarray:
        """Change the hand's velocity by (table, 2) actions from -1 to 1."""
        changes = np.clip(actions, -1, 1) * MAX_ACCELERATION_M_PER_S2
        self.hand_commands = np.clip(
            self.hand_commands + changes * SECONDS_PER_COMMAND,
            (-MAX_SPEED_M_PER_S, -MAX_SIDE_SPEED_M_PER_S),
            (MAX_SPEED_M_PER_S, MAX_SIDE_SPEED_M_PER_S),
        )
        self._move_hand()
        self.step_index += 1
        self.looks.append(self._look())
        return self._observe()

    def wait(self, on_step: Callable[[], None] | None = None) -> np.ndarray:
        """Stop the arm, let the puck slide and return how far from the target it stops."""
        self.hand_commands[:] = 0
        for _ in range(WAIT_STEP_COUNT):
            self._move_hand()
            if on_step is not None:
                on_step()
        return np.linalg.norm(self.world.puck_positions - self.targets, axis=1)

    def _move_hand(self) -> None:
        hands = calculate_hand_positions(self.world.joint_positions)
        velocities = np.einsum("nij,ni->nj", self.rotations, self.hand_commands)
        # The arm stops before it is fully stretched
        next_distances = np.linalg.norm(
            hands + velocities * SECONDS_PER_COMMAND,
            axis=1,
        )
        velocities[next_distances > MAX_HAND_DISTANCE_M] = 0
        self.world.step(
            calculate_joint_speeds(
                self.world.joint_positions,
                velocities,
                self.yaws_rad,
                SECONDS_PER_COMMAND,
            ),
        )

    def _look(self) -> np.ndarray:
        noise = self.random_generator.normal(size=(self.world.count, 2))
        return self.world.puck_positions + noise * self.noises_m

    def _observe(self) -> np.ndarray:
        tables = np.arange(self.world.count)
        history = np.stack(self.looks)
        pucks = [
            history[len(history) - 1 - age - self.delays, tables] for age in (0, 1, 2)
        ]
        hands = calculate_hand_positions(self.world.joint_positions)
        next_hands = calculate_hand_positions(
            self.world.joint_positions
            + self.world.joint_velocities * SECONDS_PER_COMMAND,
        )

        def rotate(vectors: np.ndarray) -> np.ndarray:
            return np.einsum("nij,nj->ni", self.rotations, vectors)

        return np.concatenate(
            [
                rotate(self.targets - pucks[0]),
                rotate(pucks[0] - hands) * 10,
                rotate(pucks[0] - pucks[1]) * COMMANDS_PER_SECOND,
                rotate(pucks[1] - pucks[2]) * COMMANDS_PER_SECOND,
                rotate(next_hands - hands) * COMMANDS_PER_SECOND,
                self.hand_commands,
                np.linalg.norm(hands, axis=1, keepdims=True),
                np.full((self.world.count, 1), self.step_index / PUSH_STEP_COUNT),
            ],
            axis=1,
        ).astype(np.float32)
