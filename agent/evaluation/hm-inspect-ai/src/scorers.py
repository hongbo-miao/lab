import re

from inspect_ai.scorer import Score, Scorer, Target, grouped, mean, scorer
from inspect_ai.solver import TaskState


def normalize(notes: list[str]) -> list[str]:
    """Ignore order, capital letters and punctuation when comparing notes."""
    return sorted(re.sub(r"[^\w ]", "", note).lower().strip() for note in notes)


def check(
    *,
    reply: str,
    pattern: str,
    called: list[str],
    expected_tools: list[str],
    notes: list[str],
    expected_notes: list[str],
) -> dict[str, bool]:
    """Check the reply, the tools and the notes. A question passes only if all three are right."""
    # An extra look at the notes is harmless, unless the question has nothing to do with them
    allowed = {*expected_tools, "list_notes"} if expected_tools else set()
    checks = {
        "reply": bool(reply.strip() and re.search(pattern, reply, re.IGNORECASE)),
        "tools": set(expected_tools) <= set(called) <= allowed,
        "notes": normalize(notes) == normalize(expected_notes),
    }
    return {"passed": all(checks.values()), **checks}


@scorer(
    metrics={
        "passed": [grouped(mean(), "category")],
        "reply": [mean()],
        "tools": [mean()],
        "notes": [mean()],
    },
)
def note_scorer() -> Scorer:
    async def score(state: TaskState, target: Target) -> Score:
        called = [
            call.function
            for message in state.messages
            if message.role == "assistant"
            for call in message.tool_calls or []
        ]
        notes = state.store.get("notes", [])
        checks = check(
            reply=state.output.completion,
            pattern=target.text,
            called=called,
            expected_tools=state.metadata["tools"],
            notes=notes,
            expected_notes=state.metadata["notes"],
        )
        return Score(
            value={name: int(passed) for name, passed in checks.items()},
            answer=state.output.completion,
            explanation=f"Tools called: {called}\nNotes afterwards: {notes}",
        )

    return score
