from pathlib import Path

import torch
from export_pt2 import export_pt2
from torch import nn
from torch._inductor import aoti_load_package


class TestExportPt2:
    def test_matches_model_at_another_batch_size(self, tmp_path: Path) -> None:
        model = nn.Sequential(
            nn.Conv2d(3, 4, 3),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(4, 10),
        )
        package_path = tmp_path / "model.pt2"

        export_pt2(model, package_path, torch.device("cpu"))

        images = torch.randn(3, 3, 224, 224)
        with torch.no_grad():
            expected = model(images)
        output = aoti_load_package(str(package_path))(images)
        torch.testing.assert_close(output, expected, rtol=1e-3, atol=1e-4)
