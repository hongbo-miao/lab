"""Stay where the finger can reach, and keep the box away from the shoulder."""

import math
from typing import NamedTuple

from world.types.observation import Observation

UPPER_ARM_M = 0.3
FOREARM_M = 0.3
FINGER_RADIUS_M = 0.012
HALF_LENGTH_M = 0.06
HALF_WIDTH_M = 0.03
# How far from its center the box rubs on the table
RUBBING_RADIUS_M = 0.047
METERS_PER_RADIAN = 0.05
WALKING_COST = 0.01
PUSH_LENGTHS_M = (0.01, 0.02, 0.04, 0.08, 0.16)
WALK_AROUND_M = 0.1
MIN_REACH_M = 0.15
MAX_REACH_M = 0.58
OUT_OF_REACH_COST = 1.0
START_GAP_M = 0.015
FINGER_SPEED = 0.3
SLOWEST_PUSH = 0.05
MAX_JOINT_SPEED = 1.5


class Push(NamedTuple):
    """Where to touch the box and which way to push, seen from the box."""

    x_m: float
    y_m: float
    direction_x: float
    direction_y: float


PUSHES = [
    *(
        Push(x, -side * HALF_WIDTH_M, 0, side)
        for side in (-1, 1)
        for x in (-0.045, -0.03, -0.015, 0, 0.015, 0.03, 0.045)
    ),
    *(
        Push(-side * HALF_LENGTH_M, y, side, 0)
        for side in (-1, 1)
        for y in (-0.02, -0.01, 0, 0.01, 0.02)
    ),
]


def choose_speeds(seen: Observation) -> tuple[float, float]:
    distance = math.hypot(
        seen.target_x_m - seen.box_x_m,
        seen.target_y_m - seen.box_y_m,
    )
    turn_rad = math.remainder(seen.target_rad - seen.box_rad, math.pi)
    if distance < 0.01 and abs(turn_rad) < 0.08:
        return 0, 0

    push = min(PUSHES, key=lambda push: predict_cost(seen, push))
    push_x, push_y = rotate(push.direction_x, push.direction_y, seen.box_rad)
    touch_x, touch_y = rotate(push.x_m, push.y_m, seen.box_rad)
    gap = FINGER_RADIUS_M + START_GAP_M
    start_x = seen.box_x_m + touch_x - gap * push_x
    start_y = seen.box_y_m + touch_y - gap * push_y
    speed = max(
        SLOWEST_PUSH,
        min(FINGER_SPEED, 2 * (distance + METERS_PER_RADIAN * abs(turn_rad))),
    )
    return push_from(seen, start_x, start_y, push_x, push_y, speed)


def predict_cost(seen: Observation, push: Push) -> float:
    """Return how far the box is from the target after the best length of this push."""
    lever = push.x_m * push.direction_y - push.y_m * push.direction_x
    # A push away from the center turns the box more, and moves it less
    move_per_meter = 1 / (1 + (lever / RUBBING_RADIUS_M) ** 2)
    turn_per_meter = move_per_meter * lever / RUBBING_RADIUS_M**2
    costs = []
    for length in PUSH_LENGTHS_M:
        turn_rad = length * turn_per_meter
        push_x, push_y = rotate(
            push.direction_x,
            push.direction_y,
            seen.box_rad + turn_rad / 2,
        )
        move = length * move_per_meter
        costs.append(
            math.hypot(
                seen.target_x_m - seen.box_x_m - move * push_x,
                seen.target_y_m - seen.box_y_m - move * push_y,
            )
            + METERS_PER_RADIAN
            * abs(math.remainder(seen.target_rad - seen.box_rad - turn_rad, math.pi)),
        )
    finger_x, finger_y = locate_finger(seen)
    touch_x, touch_y = rotate(push.x_m, push.y_m, seen.box_rad)
    walk_rad = math.remainder(
        math.atan2(finger_y - seen.box_y_m, finger_x - seen.box_x_m)
        - math.atan2(touch_y, touch_x),
        math.tau,
    )
    gap = FINGER_RADIUS_M + START_GAP_M
    start_x, start_y = rotate(
        push.x_m - gap * push.direction_x,
        push.y_m - gap * push.direction_y,
        seen.box_rad,
    )
    cost = min(costs) + WALKING_COST * abs(walk_rad)
    if not is_in_reach(seen.box_x_m + start_x, seen.box_y_m + start_y):
        cost += OUT_OF_REACH_COST
    return cost


def is_in_reach(x: float, y: float) -> bool:
    return MIN_REACH_M < math.hypot(x, y) < MAX_REACH_M


def rotate(x: float, y: float, angle_rad: float) -> tuple[float, float]:
    cos, sin = math.cos(angle_rad), math.sin(angle_rad)
    return cos * x - sin * y, sin * x + cos * y


def push_from(
    seen: Observation,
    start_x: float,
    start_y: float,
    push_x: float,
    push_y: float,
    speed: float,
) -> tuple[float, float]:
    """Go to the start of the push, then follow the line of the push."""
    finger_x, finger_y = locate_finger(seen)
    gap_x, gap_y = finger_x - start_x, finger_y - start_y
    sideways = abs(gap_x * push_y - gap_y * push_x)
    forward = gap_x * push_x + gap_y * push_y
    if sideways < 0.02 and -0.02 < forward < 0.06:
        return move_finger(seen, speed * push_x, speed * push_y)
    return walk_around(seen, start_x, start_y)


def walk_around(seen: Observation, x: float, y: float) -> tuple[float, float]:
    """Follow a circle around the box, until the way to the point is free."""
    finger_x, finger_y = locate_finger(seen)
    now_rad = math.atan2(finger_y - seen.box_y_m, finger_x - seen.box_x_m)
    goal_rad = math.atan2(y - seen.box_y_m, x - seen.box_x_m)
    left_rad = math.remainder(goal_rad - now_rad, math.tau)
    if abs(left_rad) < 0.3:
        return move_toward(seen, x, y)

    def find_point(angle_rad: float) -> tuple[float, float]:
        return (
            seen.box_x_m + WALK_AROUND_M * math.cos(angle_rad),
            seen.box_y_m + WALK_AROUND_M * math.sin(angle_rad),
        )

    # Take the other way around if the finger can't reach every point of this one
    way_points = [find_point(now_rad + left_rad * part / 8) for part in range(1, 8)]
    if not all(is_in_reach(*point) for point in way_points):
        left_rad -= math.copysign(math.tau, left_rad)
    return move_toward(seen, *find_point(now_rad + math.copysign(0.3, left_rad)))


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
