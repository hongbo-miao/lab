import numpy as np
from robot.utils.arm_kinematics import (
    calculate_hand_positions,
    calculate_joint_positions,
)


class TestArmKinematics:
    def test_hand_reaches_the_wanted_place(self) -> None:
        hands = np.array([[0.3, 0.1], [0.6, -0.2]])
        yaws_rad = np.array([0.2, -0.1])

        joints = calculate_joint_positions(hands, yaws_rad)

        np.testing.assert_allclose(calculate_hand_positions(joints), hands)
        np.testing.assert_allclose(joints.sum(axis=1), yaws_rad)
