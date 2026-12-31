import math

import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from visualization_msgs.msg import Marker, MarkerArray

SCAN_TIMEOUT_S = 0.5


class CollisionMonitorNode(Node):
    def __init__(self) -> None:
        super().__init__("collision_monitor_node")
        self._stop_distance_m = self.declare_parameter("stop_distance_m", 0.9).value
        self._stop_width_m = self.declare_parameter("stop_width_m", 0.7).value
        self._scan_time = None
        self._is_blocked = False

        self._command_publisher = self.create_publisher(Twist, "cmd_vel", 10)
        self._marker_publisher = self.create_publisher(MarkerArray, "markers", 10)
        self.create_subscription(LaserScan, "scan", self.receive_scan, 10)
        self.create_subscription(Twist, "cmd_vel_raw", self.receive_command, 10)

    def receive_scan(self, scan: LaserScan) -> None:
        self._scan_time = self.get_clock().now()
        is_blocked = any(
            self.is_in_stop_zone(
                scan.angle_min + index * scan.angle_increment,
                distance,
            )
            for index, distance in enumerate(scan.ranges)
            if scan.range_min <= distance <= scan.range_max
        )
        if is_blocked != self._is_blocked:
            self.get_logger().info("Path blocked" if is_blocked else "Path clear")
            if is_blocked:
                self._command_publisher.publish(Twist())
        self._is_blocked = is_blocked
        self.publish_stop_zone()

    def is_in_stop_zone(self, angle: float, distance: float) -> bool:
        ahead = distance * math.cos(angle)
        side = distance * math.sin(angle)
        return (
            0.0 < ahead < self._stop_distance_m and abs(side) < self._stop_width_m / 2
        )

    def has_recent_scan(self) -> bool:
        if self._scan_time is None:
            return False
        scan_age = self.get_clock().now() - self._scan_time
        return scan_age.nanoseconds / 1e9 <= SCAN_TIMEOUT_S

    def receive_command(self, command: Twist) -> None:
        # Without a recent scan the robot is blind, so it must not move
        if not self.has_recent_scan():
            command = Twist()
        elif self._is_blocked:
            command.linear.x = min(command.linear.x, 0.0)
        self._command_publisher.publish(command)

    def publish_stop_zone(self) -> None:
        marker = Marker()
        marker.header.frame_id = "base_link"
        marker.ns = "stop_zone"
        marker.type = Marker.CUBE
        marker.pose.position.x = self._stop_distance_m / 2
        marker.pose.position.z = 0.02
        marker.scale.x = self._stop_distance_m
        marker.scale.y = self._stop_width_m
        marker.scale.z = 0.02
        marker.color.r = 0.9 if self._is_blocked else 0.1
        marker.color.g = 0.1 if self._is_blocked else 0.8
        marker.color.b = 0.1
        marker.color.a = 0.6
        self._marker_publisher.publish(MarkerArray(markers=[marker]))


def main(args: list[str] | None = None) -> None:
    try:
        with rclpy.init(args=args):
            rclpy.spin(CollisionMonitorNode())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
