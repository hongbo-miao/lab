import numpy as np
from measurement.utils.keep_free_slide import keep_free_slide


class TestKeepFreeSlide:
    def test_drops_the_push_and_the_rest(self) -> None:
        x_m = np.array([0, 0.02, 0.12, 0.2, 0.25, 0.25, 0.25])
        positions_m = np.stack([x_m, np.zeros_like(x_m)], axis=1)

        slide = keep_free_slide(np.arange(7) * 0.1, positions_m)

        np.testing.assert_allclose(slide.distances_m, [0, 0.1, 0.18, 0.23])
        np.testing.assert_allclose(slide.times_s, [0, 0.1, 0.2, 0.3])
