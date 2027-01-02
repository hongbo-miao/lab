import math
import time

import pytest
import rclpy
from geometry_msgs.msg import TransformStamped, Twist
from rclpy.executors import SingleThreadedExecutor
from tf2_ros import TransformBroadcaster
from warehouse_robot.delivery_node import DeliveryNode, get_command

TIMEOUT_S = 10.0


def test_drives_forward_when_facing_waypoint() -> None:
    command = get_command(0.0, 0.0, 0.0, (5.0, 0.0))
    assert command is not None
    assert command.linear.x > 0.0
    assert command.angular.z == pytest.approx(0.0)


def test_turns_in_place_the_short_way() -> None:
    # The waypoint is to the lower left, so the shortest turn crosses pi
    command = get_command(0.0, 0.0, 3.0, (-5.0, -5.0))
    assert command is not None
    assert command.linear.x == pytest.approx(0.0)
    assert 0.0 < command.angular.z < math.pi


def test_returns_nothing_at_waypoint() -> None:
    assert get_command(1.0, 1.0, 0.0, (1.0, 1.05)) is None


def test_stops_when_position_is_stale() -> None:
    with rclpy.init():
        delivery_node = DeliveryNode()
        test_node = rclpy.create_node("delivery_test_node")
        commands: list[Twist] = []
        test_node.create_subscription(Twist, "cmd_vel_raw", commands.append, 10)
        broadcaster = TransformBroadcaster(test_node)
        transform = TransformStamped()
        transform.header.frame_id = "map"
        transform.child_frame_id = "base_link"
        executor = SingleThreadedExecutor()
        executor.add_node(delivery_node)
        executor.add_node(test_node)

        deadline = time.monotonic() + TIMEOUT_S
        while time.monotonic() < deadline and not commands:
            transform.header.stamp = test_node.get_clock().now().to_msg()
            broadcaster.sendTransform(transform)
            executor.spin_once(timeout_sec=0.1)
        assert commands
        assert commands[-1] != Twist()

        # Localization stops sending the position
        while time.monotonic() < deadline and commands[-1] != Twist():
            executor.spin_once(timeout_sec=0.1)
        assert commands[-1] == Twist()
