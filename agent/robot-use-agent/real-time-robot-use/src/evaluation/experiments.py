"""To try a new idea, add a switch for it, use it where it belongs, and add a line here."""

from agent.types.options import Options
from agent.types.style import Style
from evaluation.types.experiment import Experiment

MANY_TASKS_OPTIONS = Options(max_answers=12, max_answer_tokens=160)

# The first one is the one to compare with
EXPERIMENTS = (
    Experiment("copy-expert", has_practiced=False),
    Experiment("untrained", has_practiced=False, has_copied=False),
    Experiment("practice"),
    Experiment(
        "one-move",
        style=Style.ONE_MOVE,
        has_practiced=False,
        options=Options(max_answers=16),
    ),
    Experiment(
        "long-thinking",
        style=Style.LONG_THINKING,
        has_practiced=False,
        options=Options(max_answer_tokens=400),
    ),
    Experiment(
        "own-math",
        style=Style.OWN_MATH,
        has_practiced=False,
        options=Options(max_answer_tokens=400),
    ),
    Experiment(
        "forget-conversation",
        has_practiced=False,
        options=Options(remember_conversation=False),
    ),
    Experiment(
        "guess-and-check",
        has_practiced=False,
        options=Options(guess_and_check=True),
    ),
    Experiment("everything", options=Options(guess_and_check=True)),
    Experiment(
        "many-tasks-copied",
        style=Style.MANY_TASKS,
        has_practiced=False,
        options=MANY_TASKS_OPTIONS,
    ),
    Experiment(
        "notes-copied",
        style=Style.NOTES,
        has_practiced=False,
        options=MANY_TASKS_OPTIONS,
    ),
    Experiment("many-tasks", style=Style.MANY_TASKS, options=MANY_TASKS_OPTIONS),
    Experiment("notes", style=Style.NOTES, options=MANY_TASKS_OPTIONS),
)
