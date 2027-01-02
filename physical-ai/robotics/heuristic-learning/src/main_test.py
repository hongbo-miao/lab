from pathlib import Path

import main
import practice
import pytest
import train
from training.types.training_config import TrainingConfig


class TestMain:
    def test_trains_and_compares(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level("INFO")
        monkeypatch.setattr(train, "PRACTICE_EPISODE_COUNT", 2)
        monkeypatch.setattr(main, "OUTPUT_DIRECTORY", tmp_path)
        monkeypatch.setattr(main, "PRACTICE_EPISODE_COUNT", 2)
        monkeypatch.setattr(main, "TEST_EPISODE_COUNT", 2)
        monkeypatch.setattr(main, "VIDEO_EPISODES", (0,))
        monkeypatch.setattr("evaluation.utils.save_video.SPEED_UP", 100)

        config = TrainingConfig(step_count=8, world_count=4, rollout_length=2)
        train.train_seed(config, tmp_path, seed=0)
        main.main()

        assert "told its length: Program" in caplog.text
        assert "PPO, seed 0" in caplog.text
        assert (tmp_path / "versions.gif").stat().st_size > 0


class TestPractice:
    def test_latest_program_solves_practice(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level("INFO")
        monkeypatch.setattr(practice, "PRACTICE_EPISODE_COUNT", 20)

        practice.main(version=None, episode_count=1)
        assert "0 of 20 episodes failed" in caplog.text

        practice.main(version=1, episode_count=1)
        assert "Episode 0, target" in caplog.text
