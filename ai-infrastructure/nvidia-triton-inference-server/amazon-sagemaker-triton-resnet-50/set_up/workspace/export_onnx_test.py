from pathlib import Path

import onnxruntime
import torch
from export_onnx import export_onnx
from torch import nn


class TestExportOnnx:
    def test_matches_model_at_another_batch_size(self, tmp_path: Path) -> None:
        model = nn.Sequential(
            nn.Conv2d(3, 4, 3),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(4, 10),
        )
        model_path = tmp_path / "model.onnx"

        export_onnx(model, model_path)

        images = torch.randn(3, 3, 224, 224)
        with torch.no_grad():
            expected = model(images)
        session = onnxruntime.InferenceSession(model_path)
        (output,) = session.run(["output"], {"input": images.numpy()})
        torch.testing.assert_close(
            torch.from_numpy(output),
            expected,
            rtol=1e-3,
            atol=1e-4,
        )
