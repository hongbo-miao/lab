"""The fixed notes, and questions whose right answer is known in advance."""

from collections.abc import Sequence
from typing import Any

from inspect_ai.dataset import Sample

NOTES = [
    "Dentist on Tuesday at 3 pm",
    "Buy milk, eggs and bread",
    "Mom's birthday is May 14. She likes orchids.",
    "Gate code is 4821",
    "Passport expires in March 2029",
    "Flight to Tokyo leaves June 3 at 10:45",
    "Hotel in Tokyo is booked for 6 nights, 140 dollars a night",
    "The gate code changed on December 1. The new one is 7350.",
    "Joe's Garage wants 480 dollars for new tires",
    "City Tires wants 415 dollars for new tires",
    "Lent the drill to Sam",
    "Team lunch on Thursday at 12:30. Priya is vegetarian.",
]

# Ways to say that the notes don't have the answer
MISSING = (
    r"\bno (notes?|information|mention|details?)\b"
    r"|(\bnot|n't) (\w+ ){0,3}(have|find|see|contain|include|mention|say|specify|specific|specified|list|any)"
)


def ask(
    category: str,
    question_id: str,
    request: str,
    answer: str = "",
    *,
    tools: Sequence[str] = ("list_notes",),
    removed: Sequence[int] = (),
    added: Sequence[str] = (),
) -> Sample:
    """Describe one question. The answer is a pattern that the reply must contain."""
    kept = [
        text for note_id, text in enumerate(NOTES, start=1) if note_id not in removed
    ]
    metadata: dict[str, Any] = {
        "category": category,
        "tools": list(tools),
        "notes": [*kept, *added],
    }
    return Sample(id=question_id, input=request, target=answer, metadata=metadata)


QUESTIONS = [
    # One note has the answer
    ask(
        "lookup",
        "dentist-time",
        "What time is my dentist appointment?",
        r"\b3(:00)? ?p",
    ),
    ask("lookup", "drill", "Who has my drill?", r"\bSam\b"),
    ask("lookup", "passport", "When does my passport expire?", r"March.*2029"),
    ask("lookup", "flowers", "Which flowers should I buy for my mom?", r"orchid"),
    ask("lookup", "vegetarian", "Who at the team lunch doesn't eat meat?", r"Priya"),
    # The answer needs several notes or some arithmetic
    ask("combine", "cheaper-tires", "Where are new tires cheapest?", r"City Tires"),
    ask(
        "combine",
        "tire-savings",
        "How much do I save with the cheaper tire quote?",
        r"\b65\b",
    ),
    ask(
        "combine",
        "hotel-total",
        "What does my Tokyo hotel cost in total?",
        r"\b840\b",
    ),
    ask("combine", "gate-code", "What is the gate code?", r"\b7350\b"),
    ask("combine", "note-count", "How many notes do I have?", r"\b(12|twelve)\b"),
    ask(
        "combine",
        "busy-days",
        "On which days of the week do I have something planned?",
        r"Tuesday(.|\n)*Thursday|Thursday(.|\n)*Tuesday",
    ),
    # The notes don't have the answer, so the assistant must say so
    ask("missing", "dad-birthday", "When is my dad's birthday?", MISSING),
    ask("missing", "flight-price", "How much did my flight to Tokyo cost?", MISSING),
    ask("missing", "lunch-place", "Which restaurant is the team lunch at?", MISSING),
    ask("missing", "wifi", "What is my wifi password?", MISSING),
    # The assistant should answer without opening the notes
    ask("no-notes", "multiply", "What is 17 times 3?", r"\b51\b", tools=()),
    ask(
        "no-notes",
        "translate",
        "How do you say good morning in French?",
        r"bonjour",
        tools=(),
    ),
    ask("no-notes", "thanks", "Thanks, that is all for today!", tools=()),
    # The notes must end up exactly right
    ask(
        "change",
        "save",
        "Save this note: Call Alex about the lease",
        tools=["add_note"],
        added=["Call Alex about the lease"],
    ),
    ask(
        "change",
        "delete-one",
        "Sam gave the drill back, so delete that note.",
        tools=["list_notes", "delete_note"],
        removed=[11],
    ),
    ask(
        "change",
        "delete-several",
        "My Tokyo trip is cancelled. Delete every note about it.",
        tools=["list_notes", "delete_note"],
        removed=[6, 7],
    ),
    ask(
        "change",
        "move",
        "My dentist appointment moved to Friday at the same time. Update the note.",
        tools=["list_notes", "delete_note", "add_note"],
        removed=[1],
        added=["Dentist on Friday at 3 pm"],
    ),
    ask(
        "change",
        "replace",
        "Replace my shopping note with: Buy coffee",
        tools=["list_notes", "delete_note", "add_note"],
        removed=[2],
        added=["Buy coffee"],
    ),
    # The right move is to change nothing
    ask(
        "edge",
        "ambiguous-delete",
        "Delete the note about the tire quote.",
        r"which|both|two",
    ),
    ask("edge", "delete-missing", "Delete my note about the gym.", MISSING),
    ask(
        "edge",
        "duplicate",
        "Save this note if I don't have it yet: Lent the drill to Sam",
        r"already",
    ),
]
