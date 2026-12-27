from collections.abc import Callable

import torch
from robot.utils.arm_kinematics import (
    calculate_hand_positions,
    calculate_joint_positions,
    calculate_joint_speeds,
)
from world.constants.scene import COMMANDS_PER_SECOND
from world.types.conditions import Conditions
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
LOOKS_PER_OBSERVATION = 3
MAX_CAMERA_DELAY_STEPS = 3
LOOK_COUNT = LOOKS_PER_OBSERVATION + MAX_CAMERA_DELAY_STEPS

SECONDS_PER_COMMAND = 1 / COMMANDS_PER_SECOND


class PushTask:
    """
    Push the puck so that it stops on a target that the arm can't reach.

    This is the robot's own software, so it is the same in both worlds.
    """

    def __init__(self, world: World, conditions: Conditions) -> None:
        self.world = world
        world.apply_conditions(conditions)
        self.camera_noise_m = conditions.camera_noise_m.to(world.device)[:, None]
        self.camera_delay_steps = conditions.camera_delay_steps.to(world.device)
        self.tables = torch.arange(world.count, device=world.device)

    def reset(self) -> torch.Tensor:
        """Put the puck and the target in new places, and the hand behind the puck."""
        starts = torch.stack(
            [self._sample(0.32, 0.4), self._sample(-0.08, 0.08)],
            dim=1,
        )
        distances = self._sample(1.0, 1.5)
        angles = self._sample(-0.35, 0.35)
        self.targets = distances[:, None] * torch.stack(
            [angles.cos(), angles.sin()],
            dim=1,
        )
        differences = self.targets - starts
        self.yaws_rad = torch.atan2(differences[:, 1], differences[:, 0])
        forward = torch.stack([self.yaws_rad.cos(), self.yaws_rad.sin()], dim=1)
        side = torch.stack([-forward[:, 1], forward[:, 0]], dim=1)
        # From table directions to "towards the target" and "to the side"
        self.rotations = torch.stack([forward, side], dim=1)
        self.world.reset(
            calculate_joint_positions(starts - START_GAP_M * forward, self.yaws_rad),
            starts,
            torch.zeros_like(starts),
        )
        self.hand_commands = torch.zeros_like(starts)
        self.step_index = 0
        self.looks = [self._look()] * LOOK_COUNT
        return self._observe()

    def step(self, actions: torch.Tensor) -> torch.Tensor:
        """Change the hand's velocity by (table, 2) actions from -1 to 1."""
        changes = actions.clamp(-1, 1) * MAX_ACCELERATION_M_PER_S2
        commands = self.hand_commands + changes * SECONDS_PER_COMMAND
        self.hand_commands = torch.stack(
            [
                commands[:, 0].clamp(-MAX_SPEED_M_PER_S, MAX_SPEED_M_PER_S),
                commands[:, 1].clamp(-MAX_SIDE_SPEED_M_PER_S, MAX_SIDE_SPEED_M_PER_S),
            ],
            dim=1,
        )
        self._move_hand()
        self.step_index += 1
        self.looks = [*self.looks[1:], self._look()]
        return self._observe()

    def wait(self, on_step: Callable[[], None] | None = None) -> torch.Tensor:
        """Stop the arm, let the puck slide and return how far from the target it stops."""
        self.hand_commands = torch.zeros_like(self.hand_commands)
        for _ in range(WAIT_STEP_COUNT):
            self._move_hand()
            if on_step is not None:
                on_step()
        return (self.world.puck_positions - self.targets).norm(dim=1)

    def _sample(self, low: float, high: float) -> torch.Tensor:
        return torch.empty(self.world.count, device=self.world.device).uniform_(
            low,
            high,
        )

    def _move_hand(self) -> None:
        joint_positions = self.world.joint_positions.float()
        hands = calculate_hand_positions(joint_positions)
        velocities = torch.einsum("nij,ni->nj", self.rotations, self.hand_commands)
        # The arm stops before it is fully stretched
        next_distances = (hands + velocities * SECONDS_PER_COMMAND).norm(dim=1)
        velocities = velocities * (next_distances <= MAX_HAND_DISTANCE_M)[:, None]
        self.world.step(
            calculate_joint_speeds(
                joint_positions,
                velocities,
                self.yaws_rad,
                SECONDS_PER_COMMAND,
            ),
        )

    def _look(self) -> torch.Tensor:
        pucks = self.world.puck_positions.float()
        return pucks + torch.randn_like(pucks) * self.camera_noise_m

    def _observe(self) -> torch.Tensor:
        looks = torch.stack(self.looks)
        pucks = [
            looks[LOOK_COUNT - 1 - age - self.camera_delay_steps, self.tables]
            for age in range(LOOKS_PER_OBSERVATION)
        ]
        joint_positions = self.world.joint_positions.float()
        hands = calculate_hand_positions(joint_positions)
        next_hands = calculate_hand_positions(
            joint_positions + self.world.joint_velocities.float() * SECONDS_PER_COMMAND,
        )

        def rotate(vectors: torch.Tensor) -> torch.Tensor:
            return torch.einsum("nij,nj->ni", self.rotations, vectors)

        return torch.cat(
            [
                rotate(self.targets - pucks[0]),
                rotate(pucks[0] - hands) * 10,
                rotate(pucks[0] - pucks[1]) * COMMANDS_PER_SECOND,
                rotate(pucks[1] - pucks[2]) * COMMANDS_PER_SECOND,
                rotate(next_hands - hands) * COMMANDS_PER_SECOND,
                self.hand_commands,
                hands.norm(dim=1, keepdim=True),
                torch.full_like(hands[:, :1], self.step_index / PUSH_STEP_COUNT),
            ],
            dim=1,
        )
