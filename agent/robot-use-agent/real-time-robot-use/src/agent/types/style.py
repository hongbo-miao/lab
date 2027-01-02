from enum import StrEnum

from robot.types.task_kind import PRACTICED_KINDS, TaskKind


class Style(StrEnum):
    """How the expert writes its examples, and so how the model learns to answer."""

    SHORT = "short"
    ONE_MOVE = "one-move"
    LONG_THINKING = "long-thinking"
    OWN_MATH = "own-math"
    MANY_TASKS = "many-tasks"
    NOTES = "notes"

    @property
    def has_many_tasks(self) -> bool:
        return self in {Style.MANY_TASKS, Style.NOTES}

    @property
    def practiced_kinds(self) -> tuple[TaskKind, ...]:
        return PRACTICED_KINDS if self.has_many_tasks else (TaskKind.PLATE,)
