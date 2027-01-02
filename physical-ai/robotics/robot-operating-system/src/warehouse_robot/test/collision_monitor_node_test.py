import math
import time
import unittest

import pytest
import rclpy
from geometry_msgs.msg import Twist
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_testing.actions import ReadyToTest
from sensor_msgs.msg import LaserScan

TIMEOUT_S = 10.0
SPEED_M_S = 0.5
# Four beams: behind, right, ahead, left
CLEAR_RANGES = [5.0, 5.0, 5.0, 5.0]
BLOCKED_RANGES = [5.0, 5.0, 0.5, 5.0]


@pytest.mark.rostest
def generate_test_description() -> LaunchDescription:
    return LaunchDescription(
        [
            Node(package="collision_monitor", executable="collision_monitor_node"),
            ReadyToTest(),
        ],
    )


class TestCollisionMonitorNode(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        rclpy.init()

    @classmethod
    def tearDownClass(cls) -> None:
        rclpy.shutdown()

    def setUp(self) -> None:
        self.node = rclpy.create_node("collision_monitor_test_node")
        self.speeds: list[float] = []
        self.node.create_subscription(
            Twist,
            "cmd_vel",
            lambda command: self.speeds.append(command.linear.x),
            10,
        )
        self.scan_publisher = self.node.create_publisher(LaserScan, "scan", 10)
        self.command_publisher = self.node.create_publisher(Twist, "cmd_vel_raw", 10)

    def tearDown(self) -> None:
        self.node.destroy_node()

    def wait_for_speed(self, speed: float, ranges: list[float] | None) -> None:
        scan = LaserScan(
            angle_min=-math.pi,
            angle_increment=math.pi / 2,
            range_max=10.0,
            ranges=ranges or [],
        )
        command = Twist()
        command.linear.x = SPEED_M_S

        self.speeds.clear()
        deadline = time.monotonic() + TIMEOUT_S
        while time.monotonic() < deadline:
            if ranges is not None:
                self.scan_publisher.publish(scan)
            self.command_publisher.publish(command)
            rclpy.spin_once(self.node, timeout_sec=0.1)
            if self.speeds and self.speeds[-1] == speed:
                return
        self.fail(f"Expected speed {speed}, received {self.speeds}")

    def test_stops_for_obstacle_and_missing_scan(self) -> None:
        self.wait_for_speed(SPEED_M_S, CLEAR_RANGES)
        self.wait_for_speed(0.0, BLOCKED_RANGES)
        self.wait_for_speed(SPEED_M_S, CLEAR_RANGES)
        self.wait_for_speed(0.0, ranges=None)

    def test_stops_for_empty_scan(self) -> None:
        self.wait_for_speed(SPEED_M_S, CLEAR_RANGES)
        self.wait_for_speed(0.0, ranges=[])
