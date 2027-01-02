import torch
from torchvision import models


def main() -> None:
    model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT).eval()
    sample_input = torch.randn(2, 3, 224, 224)

    torch.onnx.export(
        model,
        (sample_input,),
        "model.onnx",
        input_names=["input"],
        output_names=["output"],
        dynamic_shapes=({0: torch.export.Dim("batch_size", min=1, max=128)},),
        external_data=False,
    )


if __name__ == "__main__":
    main()
