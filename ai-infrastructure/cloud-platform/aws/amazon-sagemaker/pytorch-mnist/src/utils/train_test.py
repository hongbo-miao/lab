import argparse
from pathlib import Path

import pytest
import torch
from models.net import Net
from torchvision import datasets
from utils.train import train


class TestTrain:
    def test_saves_model_without_distributed_prefix(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        monkeypatch.setattr(
            datasets,
            "MNIST",
            lambda *_, transform, **__: datasets.FakeData(
                size=8,
                image_size=(28, 28),
                transform=lambda image: transform(image.convert("L")),
            ),
        )
        for name, value in {
            "RANK": "0",
            "LOCAL_RANK": "0",
            "WORLD_SIZE": "1",
            "MASTER_ADDR": "127.0.0.1",
            "MASTER_PORT": "0",
        }.items():
            monkeypatch.setenv(name, value)

        train(
            argparse.Namespace(
                batch_size=4,
                test_batch_size=4,
                epochs=1,
                lr=0.01,
                momentum=0.5,
                seed=1,
                log_interval=1,
                data_dir="",
                model_dir=str(tmp_path),
            ),
        )

        Net().load_state_dict(torch.load(tmp_path / "model.pth", weights_only=True))
