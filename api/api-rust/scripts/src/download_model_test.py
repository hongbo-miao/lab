from pathlib import Path

import download_model
import httpx
import pytest
from torchvision import models


class TestDownloadLabels:
    def test_writes_labels_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            httpx.Client,
            "get",
            lambda _client, _url: httpx.Response(200, content=b"tench\ngoldfish\n"),
        )

        download_model.download_labels(tmp_path)

        assert (tmp_path / "labels.txt").read_text() == "tench\ngoldfish\n"


class TestDownloadResnet18:
    def test_exports_model_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        untrained_model = models.resnet18(weights=None)
        monkeypatch.setattr(models, "resnet18", lambda **_kwargs: untrained_model)

        download_model.download_resnet18(tmp_path)

        assert (tmp_path / "resnet18.onnx").exists()
