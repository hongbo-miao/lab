import math
import random

from robot.constants import CUBE_COLORS
from robot.types.scene import CubePose, Goal, Scene
from robot.types.task_kind import TaskKind

MIN_DISTANCE_M = 0.13


def create_scene(seed: int, kind: TaskKind = TaskKind.PLATE) -> Scene:
    """Place the plate and the cubes at random, well apart, and choose the cubes."""
    rng = random.Random(seed)  # noqa: S311
    spots: list[tuple[float, float]] = []
    while len(spots) < 1 + len(CUBE_COLORS):
        spot = (round(rng.uniform(0.45, 0.72), 3), round(rng.uniform(-0.2, 0.2), 3))
        if all(math.dist(spot, other) > MIN_DISTANCE_M for other in spots):
            spots.append(spot)
    (plate_x, plate_y), *cube_spots = spots
    cubes = tuple(
        CubePose(color, x, y, rng.randint(-44, 44))
        for color, (x, y) in zip(CUBE_COLORS, cube_spots, strict=True)
    )
    return Scene(create_goals(kind, rng), plate_x, plate_y, cubes)


def create_goals(kind: TaskKind, rng: random.Random) -> tuple[Goal, ...]:
    first_color = rng.choice(list(CUBE_COLORS))
    other_colors = [color for color in CUBE_COLORS if color != first_color]
    rng.shuffle(other_colors)
    first, second, third = (f"{color} cube" for color in (first_color, *other_colors))
    places = {
        TaskKind.PLATE: [(first, "plate")],
        TaskKind.STACK: [(first, second)],
        TaskKind.TWO_PLACES: [(first, "plate"), (second, third)],
        TaskKind.MOVE_AGAIN: [(first, "plate"), (second, third), (first, second)],
        TaskKind.TOWER: [(first, second), (third, first)],
        TaskKind.PLATE_TOWER: [(first, "plate"), (second, first)],
        TaskKind.TALL_PLATE_TOWER: [(first, "plate"), (second, first), (third, second)],
    }
    return tuple(Goal(cube, place) for cube, place in places[kind])
