import json
from pathlib import Path

import main
import pytest
from inspect_ai.solver import Generate, Solver, TaskState, solver


@solver
def silent_assistant(prompt: str, notes: list[str]) -> Solver:
    """Stand in for the assistant: never reply, call no tools and leave the notes alone."""
    del prompt

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        del generate
        state.store.set("notes", notes)
        return state

    return solve


class TestCompare:
    def test_lists_broken_and_fixed_questions(self) -> None:
        baseline = {"same": True, "breaks": True, "gets-fixed": False}
        current = {"same": True, "breaks": False, "gets-fixed": True, "new": False}

        assert main.compare(baseline, current) == (["breaks"], ["gets-fixed"])


class TestMain:
    def test_fails_when_the_assistant_got_worse(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(main, "note_assistant", silent_assistant)
        monkeypatch.setattr(main, "QUESTIONS", main.QUESTIONS[:2])

        monkeypatch.setattr("sys.argv", ["main.py", "--save-baseline"])
        main.main()
        baseline = json.loads(main.BASELINE_PATH.read_text())
        assert baseline == {"dentist-time": False, "drill": False}

        main.BASELINE_PATH.write_text(json.dumps(dict.fromkeys(baseline, True)))
        monkeypatch.setattr("sys.argv", ["main.py"])
        with pytest.raises(SystemExit, match="got worse"):
            main.main()
