import numpy as np
from shared.fusion.utils.project_radar_to_camera import project_radar_to_camera

CAMERA_INTRINSIC = np.array([[100.0, 0.0, 50.0], [0.0, 100.0, 50.0], [0.0, 0.0, 1.0]])


class TestProjectRadarToCamera:
    def test_keeps_image_points_paired_with_radar_points(self) -> None:
        radar_points = np.array([[0.0, 0.0, -5.0], [1.0, 0.0, 10.0], [0.0, 2.0, 20.0]])

        image_points, is_in_front = project_radar_to_camera(
            radar_points,
            CAMERA_INTRINSIC,
            np.eye(4),
        )

        np.testing.assert_allclose(image_points, [[60.0, 50.0], [50.0, 60.0]])
        np.testing.assert_array_equal(radar_points[is_in_front], radar_points[1:])

    def test_returns_no_image_points_when_all_are_behind_camera(self) -> None:
        image_points, is_in_front = project_radar_to_camera(
            np.array([[0.0, 0.0, -5.0]]),
            CAMERA_INTRINSIC,
            np.eye(4),
        )

        assert image_points.shape == (0, 2)
        assert not is_in_front.any()

    def test_handles_no_radar_points(self) -> None:
        image_points, is_in_front = project_radar_to_camera(
            np.empty((0, 3)),
            CAMERA_INTRINSIC,
            np.eye(4),
        )

        assert image_points.shape == (0, 2)
        assert is_in_front.shape == (0,)
