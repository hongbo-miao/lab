from pathlib import Path

import main
import pytest
from environment.types.task import Task
from training.types.training_config import TrainingConfig


class TestMain:
    def test_learns_both_tasks_three_ways(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        monkeypatch.setattr(main, "OUTPUT_DIRECTORY", tmp_path)
        monkeypatch.setattr(main, "VIDEO_SCENES", ((Task.BALANCE, 1000),))
        monkeypatch.setattr(main, "VIDEO_STEP_COUNT", 2)

        main.main(
            TrainingConfig(
                seeds=(0,),
                max_training_seconds=0.01,
                imagination_update_count=1,
                world_model_update_count=1,
            ),
        )

        assert (tmp_path / "three-ways.gif").stat().st_size > 0
        assert (tmp_path / "learning-curve.png").stat().st_size > 0
