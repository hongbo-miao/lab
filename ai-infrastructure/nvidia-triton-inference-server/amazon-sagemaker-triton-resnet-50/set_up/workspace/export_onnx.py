from pathlib import Path

import torch
from torchvision import models


def export_onnx(model: torch.nn.Module, model_path: Path) -> None:
    torch.onnx.export(
        model.eval(),
        (torch.randn(2, 3, 224, 224),),
        model_path,
        input_names=["input"],
        output_names=["output"],
        dynamic_shapes=({0: torch.export.Dim("batch_size", min=1, max=128)},),
        external_data=False,
    )


if __name__ == "__main__":
    export_onnx(
        models.resnet50(weights=models.ResNet50_Weights.DEFAULT),
        Path("model.onnx"),
    )
