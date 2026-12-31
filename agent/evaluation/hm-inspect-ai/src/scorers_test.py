from typing import Any

import pytest
from scorers import check

RIGHT: dict[str, Any] = {
    "reply": "Sam has it.",
    "pattern": r"\bSam\b",
    "called": ["list_notes"],
    "expected_tools": ["list_notes"],
    "notes": ["Buy milk"],
    "expected_notes": ["buy milk."],
}


class TestCheck:
    def test_everything_is_right(self) -> None:
        assert all(check(**RIGHT).values())

    @pytest.mark.parametrize(
        ("change", "failed"),
        [
            ({"reply": "I don't know."}, "reply"),
            ({"reply": "", "pattern": ""}, "reply"),
            ({"called": []}, "tools"),
            ({"called": ["list_notes", "add_note"]}, "tools"),
            ({"expected_tools": []}, "tools"),
            ({"notes": []}, "notes"),
        ],
    )
    def test_one_check_fails(self, change: dict[str, Any], failed: str) -> None:
        checks = check(**{**RIGHT, **change})

        assert [name for name, is_right in checks.items() if not is_right] == [
            "passed",
            failed,
        ]

    def test_extra_look_at_the_notes_is_fine(self) -> None:
        change: dict[str, Any] = {
            "called": ["list_notes", "add_note"],
            "expected_tools": ["add_note"],
        }

        assert check(**{**RIGHT, **change})["passed"]
