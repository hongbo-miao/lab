import logging
from pathlib import Path

import numpy as np
from measurement.utils.keep_free_slide import keep_free_slide
from measurement.utils.measure_friction import measure_friction
from measurement.utils.track_object import track_object
from world.types.world import World

logger = logging.getLogger(__name__)


def measure_videos(
    paths: list[Path],
    hue_deg: float,
    diameter_m: float,
    world: World,
) -> float:
    """Measure the friction in each video, and return the middle value."""
    frictions = []
    for path in paths:
        slide = keep_free_slide(*track_object(path, hue_deg, diameter_m))
        frictions.append(measure_friction(slide, world))
        logger.info(
            f"{path.name}: slid {slide.distances_m[-1] * 100:.0f} cm, friction {frictions[-1]:.3f}",
        )
    return float(np.median(frictions))
