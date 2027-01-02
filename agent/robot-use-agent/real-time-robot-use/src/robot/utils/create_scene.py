import math
import random

from robot.constants import CUBE_COLORS
from robot.types.scene import CubePose, Scene

MIN_DISTANCE_M = 0.13


def create_scene(seed: int) -> Scene:
    """Place the plate and the cubes at random, well apart, and choose a cube."""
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
    return Scene(rng.choice(list(CUBE_COLORS)), plate_x, plate_y, cubes)
