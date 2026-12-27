from pathlib import Path

import main
import pytest
import recommend
from retrieval.types.training_config import TrainingConfig

GENRES = ("Action", "Comedy", "Drama")
MOVIE_COUNT = 150
USER_COUNT = 60


def write_fake_movielens(directory: Path) -> Path:
    """Create people who each watch the movies of one genre in the same order."""
    (directory / "movies.dat").write_text(
        "\n".join(
            f"{movie_id}::Film {movie_id}, The (1999)::{GENRES[movie_id % 3]}"
            for movie_id in range(MOVIE_COUNT)
        ),
    )
    (directory / "ratings.dat").write_text(
        "\n".join(
            f"{user_id}::{(user_id + 3 * step) % MOVIE_COUNT}::5::{user_id * 1000 + step}"
            for user_id in range(USER_COUNT)
            for step in range(20)
        ),
    )
    return directory


class TestMain:
    def test_trains_and_recommends(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level("INFO")
        monkeypatch.setattr(main, "download_movielens", write_fake_movielens)
        monkeypatch.setattr(main, "OUTPUT_DIRECTORY", tmp_path)
        monkeypatch.setattr(recommend, "RECOMMENDER_PATH", tmp_path / "recommender.pt")

        main.main(TrainingConfig(epoch_count=2, evaluation_interval=1))
        caplog.clear()
        recommend.main(["film 12", "film 15"], diversity=0.1)

        lines = [record.getMessage() for record in caplog.records]
        assert lines[1] == "  The Film 12 (1999) - Action"
        recommended_lines = lines[lines.index("You may like:") + 1 :]
        assert len(set(recommended_lines)) == 10
        assert not set(recommended_lines) & set(lines[1:3])
