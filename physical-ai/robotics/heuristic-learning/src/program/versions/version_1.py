"""First try: get behind the box, then push it toward the target."""

import math

from world.types.observation import Observation

UPPER_ARM_M = 0.3
FOREARM_M = 0.3
BEHIND_M = 0.09
FINGER_SPEED = 0.3
MAX_JOINT_SPEED = 1.5


def choose_speeds(seen: Observation) -> tuple[float, float]:
    finger_x, finger_y = locate_finger(seen)
    to_target_x = seen.target_x_m - seen.box_x_m
    to_target_y = seen.target_y_m - seen.box_y_m
    distance = math.hypot(to_target_x, to_target_y)
    if distance < 0.01:
        return 0, 0

    push_x, push_y = to_target_x / distance, to_target_y / distance
    behind_x = seen.box_x_m - BEHIND_M * push_x
    behind_y = seen.box_y_m - BEHIND_M * push_y
    from_box_x, from_box_y = finger_x - seen.box_x_m, finger_y - seen.box_y_m
    sideways = abs(from_box_x * push_y - from_box_y * push_x)
    is_behind = from_box_x * push_x + from_box_y * push_y < 0
    if is_behind and sideways < 0.02:
        return move_finger(seen, FINGER_SPEED * push_x, FINGER_SPEED * push_y)
    return move_toward(seen, behind_x, behind_y)


def locate_finger(seen: Observation) -> tuple[float, float]:
    forearm_rad = seen.shoulder_rad + seen.elbow_rad
    return (
        UPPER_ARM_M * math.cos(seen.shoulder_rad) + FOREARM_M * math.cos(forearm_rad),
        UPPER_ARM_M * math.sin(seen.shoulder_rad) + FOREARM_M * math.sin(forearm_rad),
    )


def move_toward(seen: Observation, x: float, y: float) -> tuple[float, float]:
    finger_x, finger_y = locate_finger(seen)
    gap_x, gap_y = x - finger_x, y - finger_y
    gap = max(math.hypot(gap_x, gap_y), 1e-6)
    speed = min(FINGER_SPEED, 10 * gap)
    return move_finger(seen, speed * gap_x / gap, speed * gap_y / gap)


def move_finger(
    seen: Observation,
    speed_x: float,
    speed_y: float,
) -> tuple[float, float]:
    """Turn a finger speed in m/s into joint speeds between -1 and 1."""
    finger_x, finger_y = locate_finger(seen)
    forearm_x = finger_x - UPPER_ARM_M * math.cos(seen.shoulder_rad)
    forearm_y = finger_y - UPPER_ARM_M * math.sin(seen.shoulder_rad)
    # Finger speed = shoulder * (-finger_y, finger_x) + elbow * (-forearm_y, forearm_x)
    determinant = finger_x * forearm_y - finger_y * forearm_x
    shoulder = (speed_x * forearm_x + speed_y * forearm_y) / determinant
    elbow = -(speed_x * finger_x + speed_y * finger_y) / determinant
    fastest = max(abs(shoulder), abs(elbow), MAX_JOINT_SPEED)
    return shoulder / fastest, elbow / fastest
