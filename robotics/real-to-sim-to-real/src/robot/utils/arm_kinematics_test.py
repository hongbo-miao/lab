import torch
from robot.utils.arm_kinematics import (
    calculate_hand_positions,
    calculate_joint_positions,
    calculate_joint_speeds,
)


class TestArmKinematics:
    def test_hand_reaches_the_wanted_place(self) -> None:
        hands = torch.tensor([[0.3, 0.1], [0.6, -0.2]])
        yaws_rad = torch.tensor([0.2, -0.1])

        joints = calculate_joint_positions(hands, yaws_rad)

        torch.testing.assert_close(calculate_hand_positions(joints), hands)
        torch.testing.assert_close(joints.sum(dim=1), yaws_rad)

    def test_joints_move_smoothly_behind_the_robot(self) -> None:
        yaws_rad = torch.tensor([3.0])
        joints = calculate_joint_positions(torch.tensor([[-0.4, 0.001]]), yaws_rad)

        speeds = calculate_joint_speeds(
            joints,
            torch.tensor([[0.0, -0.1]]),
            yaws_rad,
            duration_s=0.04,
        )

        assert speeds.abs().max() < 1
