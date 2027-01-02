"""Walk around the box, instead of bumping into it on the way."""

import math

from world.types.observation import Observation

UPPER_ARM_M = 0.3
FOREARM_M = 0.3
BEHIND_M = 0.09
END_OF_SIDE_M = 0.045
BESIDE_M = 0.06
WALK_AROUND_M = 0.1
SMALL_TURN_RAD = 0.1
FINGER_SPEED = 0.3
MAX_JOINT_SPEED = 1.5


def choose_speeds(seen: Observation) -> tuple[float, float]:
    to_target_x = seen.target_x_m - seen.box_x_m
    to_target_y = seen.target_y_m - seen.box_y_m
    distance = math.hypot(to_target_x, to_target_y)
    # The box looks the same after half a turn
    turn_rad = math.remainder(seen.target_rad - seen.box_rad, math.pi)

    if abs(turn_rad) > SMALL_TURN_RAD:
        # Of the two ends that turn the box the right way, take the one that
        # also pushes it toward the target
        along_x, along_y = math.cos(seen.box_rad), math.sin(seen.box_rad)
        push_x, push_y = -along_y, along_x
        side = 1 if push_x * to_target_x + push_y * to_target_y > 0 else -1
        push_x, push_y = side * push_x, side * push_y
        end = side * math.copysign(END_OF_SIDE_M, turn_rad)
        start_x = seen.box_x_m + end * along_x - BESIDE_M * push_x
        start_y = seen.box_y_m + end * along_y - BESIDE_M * push_y
        return push_from(seen, start_x, start_y, push_x, push_y)

    if distance < 0.01:
        return 0, 0
    push_x, push_y = to_target_x / distance, to_target_y / distance
    start_x = seen.box_x_m - BEHIND_M * push_x
    start_y = seen.box_y_m - BEHIND_M * push_y
    return push_from(seen, start_x, start_y, push_x, push_y)


def push_from(
    seen: Observation,
    start_x: float,
    start_y: float,
    push_x: float,
    push_y: float,
) -> tuple[float, float]:
    """Go to the start of the push, then follow the line of the push."""
    finger_x, finger_y = locate_finger(seen)
    gap_x, gap_y = finger_x - start_x, finger_y - start_y
    sideways = abs(gap_x * push_y - gap_y * push_x)
    forward = gap_x * push_x + gap_y * push_y
    if sideways < 0.02 and -0.02 < forward < BEHIND_M:
        return move_finger(seen, FINGER_SPEED * push_x, FINGER_SPEED * push_y)
    return walk_around(seen, start_x, start_y)


def walk_around(seen: Observation, x: float, y: float) -> tuple[float, float]:
    """Follow a circle around the box, until the way to the point is free."""
    finger_x, finger_y = locate_finger(seen)
    now_rad = math.atan2(finger_y - seen.box_y_m, finger_x - seen.box_x_m)
    goal_rad = math.atan2(y - seen.box_y_m, x - seen.box_x_m)
    left_rad = math.remainder(goal_rad - now_rad, math.tau)
    if abs(left_rad) < 0.3:
        return move_toward(seen, x, y)
    next_rad = now_rad + math.copysign(0.3, left_rad)
    return move_toward(
        seen,
        seen.box_x_m + WALK_AROUND_M * math.cos(next_rad),
        seen.box_y_m + WALK_AROUND_M * math.sin(next_rad),
    )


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
