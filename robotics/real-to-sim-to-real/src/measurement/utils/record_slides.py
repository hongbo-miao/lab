from pathlib import Path

import imageio_ffmpeg
import torch
from rendering.world_renderer import WorldRenderer
from world.constants.scene import COMMANDS_PER_SECOND
from world.types.world import World

VIDEO_SIZE = (1280, 720)
FRAME_COUNT = 45
ARM_OUT_OF_THE_WAY_RAD = (2.4, 0.8, 0.0)


def record_slides(world: World, directory: Path) -> list[Path]:
    """Film the puck from above while it slides, once per table."""
    speeds = torch.empty(world.count).uniform_(1.0, 1.6)
    angles = torch.empty(world.count).uniform_(-0.3, 0.3)
    world.reset(
        torch.tensor(ARM_OUT_OF_THE_WAY_RAD).repeat(world.count, 1),
        torch.tensor([0.2, 0.0]).repeat(world.count, 1),
        speeds[:, None] * torch.stack([angles.cos(), angles.sin()], dim=1),
    )
    paths = [directory / f"slide_{index + 1}.mp4" for index in range(world.count)]
    writers = [
        imageio_ffmpeg.write_frames(str(path), VIDEO_SIZE, fps=COMMANDS_PER_SECOND)
        for path in paths
    ]
    renderer = WorldRenderer(*VIDEO_SIZE)
    for writer in writers:
        writer.send(None)
    for _ in range(FRAME_COUNT):
        for index, writer in enumerate(writers):
            writer.send(renderer.render(world, index, "overhead").tobytes())
        world.step(torch.zeros((world.count, 3)))
    for writer in writers:
        writer.close()
    renderer.close()
    return paths
