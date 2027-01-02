from pathlib import Path

import torch
from torch._inductor import aoti_compile_and_package
from torchvision import models


def export_pt2(
    model: torch.nn.Module,
    package_path: Path,
    device: torch.device,
) -> None:
    exported_program = torch.export.export(
        model.eval().to(device),
        (torch.randn(2, 3, 224, 224, device=device),),
        dynamic_shapes=({0: torch.export.Dim("batch_size", min=1, max=128)},),
    )
    aoti_compile_and_package(exported_program, package_path=str(package_path))


if __name__ == "__main__":
    export_pt2(
        models.resnet50(weights=models.ResNet50_Weights.DEFAULT),
        Path("model.pt2"),
        torch.device("cuda"),
    )
