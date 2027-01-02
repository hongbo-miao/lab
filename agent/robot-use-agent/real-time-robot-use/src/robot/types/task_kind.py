from enum import StrEnum


class TaskKind(StrEnum):
    """What goes where. A, B and C are the three cubes in a random order."""

    PLATE = "A on the plate"
    STACK = "A on B"
    TWO_PLACES = "A on the plate, B on C"
    MOVE_AGAIN = "A on the plate, B on C, A on B"
    TOWER = "A on B, C on A"
    PLATE_TOWER = "A on the plate, B on A"
    TALL_PLATE_TOWER = "A on the plate, B on A, C on B"


PRACTICED_KINDS = (
    TaskKind.PLATE,
    TaskKind.STACK,
    TaskKind.TWO_PLACES,
    TaskKind.MOVE_AGAIN,
)
NEW_KINDS = (TaskKind.TOWER, TaskKind.PLATE_TOWER, TaskKind.TALL_PLATE_TOWER)
