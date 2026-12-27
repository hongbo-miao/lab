import argparse
import logging
from pathlib import Path

from measurement.utils.measure_videos import measure_videos
from world.mujoco_world import MujocoWorld

logger = logging.getLogger(__name__)

TABLE_COUNT = 1024


def main() -> None:
    """Measure the friction of a real object from your own videos."""
    parser = argparse.ArgumentParser()
    parser.add_argument("videos", type=Path, nargs="+")
    parser.add_argument("--diameter-cm", type=float, required=True)
    parser.add_argument(
        "--hue",
        type=float,
        required=True,
        help="Color of the object: 0 is red, 60 yellow, 120 green, 220 blue",
    )
    arguments = parser.parse_args()
    friction = measure_videos(
        arguments.videos,
        arguments.hue,
        arguments.diameter_cm / 100,
        MujocoWorld(TABLE_COUNT),
    )
    logger.info(f"Friction: {friction:.3f}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
