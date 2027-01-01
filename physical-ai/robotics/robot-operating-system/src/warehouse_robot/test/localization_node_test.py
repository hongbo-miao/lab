import math
import time
import unittest

import pytest
import rclpy
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_testing.actions import ReadyToTest
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener
from warehouse_robot.warehouse_simulator_node import ROBOT_START

TIMEOUT_S = 15.0
MAX_ERROR_M = 0.1


@pytest.mark.rostest
def generate_test_description() -> LaunchDescription:
    return LaunchDescription(
        [
            Node(package="warehouse_robot", executable="warehouse_simulator_node"),
            Node(
                package="localization",
                executable="localization_node",
                parameters=[{"start_x": 4.5, "start_y": 1.5, "start_yaw": 2.84}],
            ),
            ReadyToTest(),
        ],
    )


class TestLocalizationNode(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        rclpy.init()

    @classmethod
    def tearDownClass(cls) -> None:
        rclpy.shutdown()

    def setUp(self) -> None:
        self.node = rclpy.create_node("localization_test_node")
        self.transform_buffer = Buffer()
        self.transform_listener = TransformListener(self.transform_buffer, self.node)

    def tearDown(self) -> None:
        self.node.destroy_node()

    def test_finds_robot_from_rough_start_position(self) -> None:
        error = math.inf
        deadline = time.monotonic() + TIMEOUT_S
        while time.monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.1)
            if not self.transform_buffer.can_transform("map", "base_link", Time()):
                continue
            position = self.transform_buffer.lookup_transform(
                "map",
                "base_link",
                Time(),
            ).transform.translation
            error = math.dist((position.x, position.y), ROBOT_START[:2])
            if error < MAX_ERROR_M:
                return
        self.fail(f"The robot is still {error} m off")
