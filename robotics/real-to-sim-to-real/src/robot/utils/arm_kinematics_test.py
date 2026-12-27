import torch
from robot.utils.arm_kinematics import (
    calculate_hand_positions,
    calculate_joint_positions,
)


class TestArmKinematics:
    def test_hand_reaches_the_wanted_place(self) -> None:
        hands = torch.tensor([[0.3, 0.1], [0.6, -0.2]])
        yaws_rad = torch.tensor([0.2, -0.1])

        joints = calculate_joint_positions(hands, yaws_rad)

        torch.testing.assert_close(calculate_hand_positions(joints), hands)
        torch.testing.assert_close(joints.sum(dim=1), yaws_rad)
