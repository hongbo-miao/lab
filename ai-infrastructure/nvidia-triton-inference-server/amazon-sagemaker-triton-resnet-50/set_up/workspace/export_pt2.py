import torch
from torch._inductor import aoti_compile_and_package
from torchvision import models


def main() -> None:
    model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT).eval().cuda()
    sample_input = torch.randn(2, 3, 224, 224, device="cuda")

    exported_program = torch.export.export(
        model,
        (sample_input,),
        dynamic_shapes=({0: torch.export.Dim("batch_size", min=1, max=128)},),
    )
    aoti_compile_and_package(
        exported_program,
        package_path="model.pt2",
    )


if __name__ == "__main__":
    main()
