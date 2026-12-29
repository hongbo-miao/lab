import numpy as np
from measurement.types.slide import Slide

STOPPED_SPEED_M_PER_S = 0.05


def keep_free_slide(times_s: np.ndarray, positions_m: np.ndarray) -> Slide:
    """Keep the frames from the fastest moment, when the hand let go, until the object stops."""
    speeds = np.linalg.norm(np.diff(positions_m, axis=0), axis=1) / np.diff(times_s)
    start = int(np.argmax(speeds))
    is_stopped = speeds[start:] < STOPPED_SPEED_M_PER_S
    end = start + int(np.argmax(is_stopped)) if is_stopped.any() else len(speeds)
    return Slide(
        times_s=times_s[start : end + 1] - times_s[start],
        distances_m=np.linalg.norm(
            positions_m[start : end + 1] - positions_m[start],
            axis=1,
        ),
    )
