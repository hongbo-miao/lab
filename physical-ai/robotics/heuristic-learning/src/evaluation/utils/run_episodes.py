from collections.abc import Callable

import numpy as np
from evaluation.types.episodes import Episodes
from world.push_world import EPISODE_STEP_COUNT, PushWorld
from world.types.conditions import Conditions


def run_episodes(
    choose_actions: Callable[[np.ndarray], np.ndarray],
    conditions: Conditions,
    count: int,
    seed: int,
) -> Episodes:
    joints, fingers, boxes = [], [], []
    with PushWorld(conditions, count, seed) as world:
        for _ in range(EPISODE_STEP_COUNT):
            world.step(choose_actions(world.observe()))
            joints.append(world.joints)
            fingers.append(world.fingers)
            boxes.append(world.boxes)
        return Episodes(
            np.stack(joints),
            np.stack(fingers),
            np.stack(boxes),
            world.targets,
        )
