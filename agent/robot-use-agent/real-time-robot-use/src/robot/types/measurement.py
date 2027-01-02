from dataclasses import dataclass


@dataclass(frozen=True)
class Measurement:
    name: str
    x: float
    y: float
    top: float
    yaw: float

    def __str__(self) -> str:
        return f"{self.name}: x {self.x:.3f} y {self.y:.3f} top {self.top:.3f} yaw {self.yaw:.0f}"


@dataclass(frozen=True)
class Sighting:
    """Where an object is in the picture, before any 3D math."""

    name: str
    column: int
    row: int
    depth: float
    yaw: float

    def __str__(self) -> str:
        return f"{self.name}: column {self.column} row {self.row} depth {self.depth:.3f} yaw {self.yaw:.0f}"
