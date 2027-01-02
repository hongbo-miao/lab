from dataclasses import dataclass


@dataclass(frozen=True)
class CubePose:
    color: str
    x: float
    y: float
    yaw: float  # degrees


@dataclass(frozen=True)
class Scene:
    """One task: where everything starts, and which cube goes on the plate."""

    target_color: str
    plate_x: float
    plate_y: float
    cubes: tuple[CubePose, ...]

    @property
    def instruction(self) -> str:
        return f"put the {self.target_color} cube on the plate"
