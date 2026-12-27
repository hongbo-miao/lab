from pathlib import Path

import imageio_ffmpeg
import numpy as np
from rendering.world_renderer import WorldRenderer
from world.constants.scene import COMMANDS_PER_SECOND
from world.types.world import World

VIDEO_SIZE = (1280, 720)
FRAME_COUNT = 45
ARM_OUT_OF_THE_WAY_RAD = (2.4, 0.8, 0.0)


def record_slides(world: World, directory: Path, seed: int) -> list[Path]:
    """Film the puck from above while it slides, once per table."""
    random_generator = np.random.default_rng(seed)
    speeds = random_generator.uniform(1.0, 1.6, world.count)
    angles = random_generator.uniform(-0.3, 0.3, world.count)
    world.reset(
        np.tile(ARM_OUT_OF_THE_WAY_RAD, (world.count, 1)),
        np.tile([0.2, 0.0], (world.count, 1)),
        speeds[:, None] * np.stack([np.cos(angles), np.sin(angles)], axis=1),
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
        world.step(np.zeros((world.count, 3)))
    for writer in writers:
        writer.close()
    renderer.close()
    return paths
