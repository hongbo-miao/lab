from pathlib import Path

import imageio_ffmpeg
import numpy as np

FRAME_WIDTH_PX = 1280
MAX_HUE_DIFFERENCE_DEG = 20
MIN_SATURATION = 0.5
MIN_BRIGHTNESS = 0.2


def track_object(
    path: Path,
    hue_deg: float,
    diameter_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Find a round object by its color in a video that was filmed from straight above.

    Return the times and the (frame, 2) positions.
    """
    metadata_reader = imageio_ffmpeg.read_frames(str(path))
    frames_per_second = next(metadata_reader)["fps"]
    metadata_reader.close()
    # Phones film with a changing frame rate, so ask for evenly spaced frames
    reader = imageio_ffmpeg.read_frames(
        str(path),
        output_params=[
            "-vf",
            f"scale={FRAME_WIDTH_PX}:-2",
            "-r",
            str(frames_per_second),
        ],
    )
    next(reader)
    centers, areas, frame_indexes = [], [], []
    for frame_index, buffer in enumerate(reader):
        frame = np.frombuffer(buffer, np.uint8).reshape(-1, FRAME_WIDTH_PX, 3)
        rows, columns = np.nonzero(find_color(frame, hue_deg))
        if len(rows) > 0:
            centers.append([np.median(columns), -np.median(rows)])
            areas.append(len(rows))
            frame_indexes.append(frame_index)
    if not centers:
        msg = f"No object with hue {hue_deg} in {path}"
        raise ValueError(msg)
    # The known size of the object tells how large a pixel is
    diameter_px = 2 * np.sqrt(np.median(areas) / np.pi)
    return (
        np.array(frame_indexes) / frames_per_second,
        np.array(centers) * diameter_m / diameter_px,
    )


def find_color(frame: np.ndarray, hue_deg: float) -> np.ndarray:
    """Return which pixels have a strong color close to the hue (0 red, 120 green, 240 blue)."""
    colors = frame.astype(np.float32) / 255
    brightness = colors.max(axis=-1)
    chroma = brightness - colors.min(axis=-1)
    red, green, blue = np.moveaxis(colors, -1, 0)
    angles_deg = np.degrees(
        np.arctan2(np.sqrt(3) * (green - blue), 2 * red - green - blue),
    )
    differences = np.abs((angles_deg - hue_deg + 180) % 360 - 180)
    return (
        (differences < MAX_HUE_DIFFERENCE_DEG)
        & (chroma > MIN_SATURATION * brightness)
        & (brightness > MIN_BRIGHTNESS)
    )
