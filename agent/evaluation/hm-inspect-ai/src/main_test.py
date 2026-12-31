from main import compare


class TestCompare:
    def test_lists_broken_and_fixed_questions(self) -> None:
        baseline = {"same": True, "breaks": True, "gets-fixed": False}
        current = {"same": True, "breaks": False, "gets-fixed": True, "new": False}

        assert compare(baseline, current) == (["breaks"], ["gets-fixed"])
