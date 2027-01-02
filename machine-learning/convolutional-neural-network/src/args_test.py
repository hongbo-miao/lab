import pytest
from args import get_args


class TestGetArgs:
    @pytest.mark.parametrize(
        ("arguments", "expected"),
        [([], False), (["--should_download_original_data"], True)],
    )
    def test_reads_download_flag(
        self,
        monkeypatch: pytest.MonkeyPatch,
        arguments: list[str],
        expected: bool,
    ) -> None:
        monkeypatch.setattr("sys.argv", ["main.py", *arguments])

        assert get_args().should_download_original_data is expected

    def test_rejects_value_after_download_flag(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            "sys.argv",
            ["main.py", "--should_download_original_data", "False"],
        )

        with pytest.raises(SystemExit):
            get_args()
