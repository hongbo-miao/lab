from pathlib import Path

import imageio_ffmpeg
import numpy as np
import pytest
from measurement.utils.track_object import FRAME_WIDTH_PX, track_object

HEIGHT_PX = 720
RADIUS_PX = 20


class TestTrackObject:
    def test_measures_a_moving_blue_disk(self, tmp_path: Path) -> None:
        path = tmp_path / "slide.mp4"
        rows, columns = np.mgrid[:HEIGHT_PX, :FRAME_WIDTH_PX]
        writer = imageio_ffmpeg.write_frames(
            str(path),
            (FRAME_WIDTH_PX, HEIGHT_PX),
            fps=25,
        )
        writer.send(None)
        for x_px in (200, 400, 600):
            frame = np.full((HEIGHT_PX, FRAME_WIDTH_PX, 3), 150, dtype=np.uint8)
            is_disk = (rows - 300) ** 2 + (columns - x_px) ** 2 < RADIUS_PX**2
            frame[is_disk] = (20, 80, 230)
            writer.send(frame.tobytes())
        writer.close()

        times_s, positions_m = track_object(path, hue_deg=220, diameter_m=0.08)

        np.testing.assert_allclose(times_s, [0, 0.04, 0.08])
        # 200 px are 5 diameters
        assert np.diff(positions_m[:, 0]) == pytest.approx([0.4, 0.4], rel=0.05)
