import os
from typing import Self

import mujoco
import mujoco.rollout
import numpy as np
from world.types.conditions import Conditions
from world.utils.create_model import (
    BOX_CENTER_HEIGHT_M,
    PHYSICS_STEP_SECONDS,
    UPPER_ARM_LENGTH_M,
    create_model,
)
from world.utils.measure_errors import measure_position_errors

DECISIONS_PER_SECOND = 20
EPISODE_STEP_COUNT = 15 * DECISIONS_PER_SECOND
MAX_JOINT_SPEED = 1.5
MIN_DISTANCE_M = 0.25
MAX_DISTANCE_M = 0.45
MIN_PUSH_M = 0.1
MIN_FINGER_GAP_M = 0.1
PHYSICS_STEP_COUNT = round(1 / DECISIONS_PER_SECOND / PHYSICS_STEP_SECONDS)


class PushWorld:
    """Many copies of the same table, each with its own box and target."""

    def __init__(self, conditions: Conditions, count: int, seed: int) -> None:
        self.conditions = conditions
        self.model = create_model(conditions)
        thread_count = os.cpu_count() or 1
        self.data = [mujoco.MjData(self.model) for _ in range(thread_count)]
        self.rollout = mujoco.rollout.Rollout(nthread=thread_count)
        self.random = np.random.default_rng(seed)
        # Time, 9 positions (2 joints, box x y z and rotation), 8 velocities
        self.states = np.zeros((count, 18))
        self.targets = np.zeros((count, 3))
        self.seen_boxes = np.zeros((conditions.camera_delay_steps + 1, count, 3))
        self.reset(np.ones(count, dtype=bool))

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.rollout.close()

    @property
    def joints(self) -> np.ndarray:
        return self.states[:, 1:3]

    @property
    def boxes(self) -> np.ndarray:
        """Return x, y and the angle of each box."""
        angles = 2 * np.arctan2(self.states[:, 9], self.states[:, 6])
        return np.column_stack([self.states[:, 3:5], angles])

    @property
    def fingers(self) -> np.ndarray:
        return self.locate_fingers(self.joints)

    def locate_fingers(self, joints: np.ndarray) -> np.ndarray:
        upper_arm, forearm = joints[:, 0], joints.sum(axis=1)
        length_m = self.conditions.forearm_length_m
        return np.column_stack(
            [
                UPPER_ARM_LENGTH_M * np.cos(upper_arm) + length_m * np.cos(forearm),
                UPPER_ARM_LENGTH_M * np.sin(upper_arm) + length_m * np.sin(forearm),
            ],
        )

    def sample_directions(self, count: int) -> np.ndarray:
        return self.random.uniform(
            self.conditions.min_direction_rad,
            self.conditions.max_direction_rad,
            count,
        )

    def sample_places(self, count: int) -> np.ndarray:
        distances = self.random.uniform(MIN_DISTANCE_M, MAX_DISTANCE_M, count)
        directions = self.sample_directions(count)
        return np.column_stack(
            [
                distances * np.cos(directions),
                distances * np.sin(directions),
                self.random.uniform(-np.pi, np.pi, count),
            ],
        )

    def reset(self, is_reset: np.ndarray) -> None:
        remaining = np.flatnonzero(is_reset)
        while len(remaining):
            count = len(remaining)
            boxes, targets = self.sample_places(count), self.sample_places(count)
            joints = np.column_stack(
                [
                    self.sample_directions(count) - 0.8,
                    self.random.uniform(1.2, 2.0, count),
                ],
            )
            self.states[remaining] = 0
            self.states[remaining, 1:3] = joints
            self.states[remaining, 3:5] = boxes[:, :2]
            self.states[remaining, 5] = BOX_CENTER_HEIGHT_M
            self.states[remaining, 6] = np.cos(boxes[:, 2] / 2)
            self.states[remaining, 9] = np.sin(boxes[:, 2] / 2)
            self.targets[remaining] = targets
            gaps = measure_position_errors(self.locate_fingers(joints), boxes)
            pushes = measure_position_errors(boxes, targets)
            remaining = remaining[(gaps < MIN_FINGER_GAP_M) | (pushes < MIN_PUSH_M)]
        self.seen_boxes[:, is_reset] = self.boxes[is_reset]

    def step(self, actions: np.ndarray) -> None:
        """Turn both joints for 0.05 seconds, at speeds between -1 and 1."""
        speeds = MAX_JOINT_SPEED * np.clip(actions, -1, 1)
        states, _ = self.rollout.rollout(
            self.model,
            self.data,
            self.states,
            np.repeat(speeds[:, None], PHYSICS_STEP_COUNT, axis=1),
        )
        self.states = states[:, -1].copy()
        self.seen_boxes = np.roll(self.seen_boxes, -1, axis=0)
        self.seen_boxes[-1] = self.boxes

    def observe(self) -> np.ndarray:
        noise = self.random.normal(size=self.targets.shape) * [
            self.conditions.position_noise_m,
            self.conditions.position_noise_m,
            self.conditions.angle_noise_rad,
        ]
        return np.column_stack([self.joints, self.seen_boxes[0] + noise, self.targets])
