from dataclasses import dataclass


@dataclass(frozen=True)
class CubePose:
    color: str
    x: float
    y: float
    yaw: float  # degrees


@dataclass(frozen=True)
class Goal:
    """One cube, and the plate or the cube that it goes on."""

    cube: str
    place: str


@dataclass(frozen=True)
class Scene:
    """One task: where everything starts, and where it has to go."""

    goals: tuple[Goal, ...]
    plate_x: float
    plate_y: float
    cubes: tuple[CubePose, ...]

    @property
    def instruction(self) -> str:
        steps = [f"the {goal.cube} on the {goal.place}" for goal in self.goals]
        return f"put {', then '.join(steps)}"
