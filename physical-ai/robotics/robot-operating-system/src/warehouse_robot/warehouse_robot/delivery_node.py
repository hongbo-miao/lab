import math

import rclpy
from geometry_msgs.msg import Twist
from rclpy.duration import Duration
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import Marker, MarkerArray

CONTROL_PERIOD_S = 0.05
HANDLING_TIME_S = 2.0
POSITION_TIMEOUT = Duration(seconds=0.5)

SHELF = (4.0, 1.2)
PACKING_STATION = (10.8, 4.5)
CORNERS = ((1.2, 1.2), (1.2, 4.5))
ROUTE_TO_PACKING_STATION = (*CORNERS, PACKING_STATION)
ROUTE_TO_SHELF = (*reversed(CORNERS), SHELF)

ARRIVAL_DISTANCE_M = 0.1
MAX_SPEED_M_S = 0.6
MAX_TURN_SPEED_RAD_S = 1.5
MAX_DRIVING_ANGLE_RAD = 0.2


def get_command(
    x: float,
    y: float,
    yaw: float,
    waypoint: tuple[float, float],
) -> Twist | None:
    distance = math.hypot(waypoint[0] - x, waypoint[1] - y)
    if distance < ARRIVAL_DISTANCE_M:
        return None

    angle = math.atan2(waypoint[1] - y, waypoint[0] - x) - yaw
    angle = math.atan2(math.sin(angle), math.cos(angle))
    command = Twist()
    command.angular.z = max(
        -MAX_TURN_SPEED_RAD_S,
        min(2.0 * angle, MAX_TURN_SPEED_RAD_S),
    )
    # Turn in place first, then drive
    if abs(angle) < MAX_DRIVING_ANGLE_RAD:
        command.linear.x = min(distance, MAX_SPEED_M_S)
    return command


class DeliveryNode(Node):
    def __init__(self) -> None:
        super().__init__("delivery_node")
        self._is_carrying = False
        self._delivery_count = 0
        # The robot starts at the shelf, so it loads first
        self._waypoints: list[tuple[float, float]] = []
        self._handling_start_time = self.get_clock().now()

        self._command_publisher = self.create_publisher(Twist, "cmd_vel_raw", 10)
        self._marker_publisher = self.create_publisher(MarkerArray, "markers", 10)
        self._transform_buffer = Buffer()
        self._transform_listener = TransformListener(self._transform_buffer, self)
        self.create_timer(CONTROL_PERIOD_S, self.control)

    def control(self) -> None:
        try:
            transform = self._transform_buffer.lookup_transform(
                "map",
                "base_link",
                Time(),
            )
        except TransformException:
            # The robot does not know its position yet
            return
        # The buffer keeps returning the last position when localization stops
        position_age = self.get_clock().now() - Time.from_msg(transform.header.stamp)
        if position_age > POSITION_TIMEOUT:
            self._command_publisher.publish(Twist())
            return
        self.publish_goods()
        if not self._waypoints:
            self.handle_goods()
            return

        pose = transform.transform
        yaw = 2 * math.atan2(pose.rotation.z, pose.rotation.w)
        command = get_command(
            pose.translation.x,
            pose.translation.y,
            yaw,
            self._waypoints[0],
        )
        if command is None:
            self._waypoints.pop(0)
            self._handling_start_time = self.get_clock().now()
            command = Twist()
        self._command_publisher.publish(command)

    def handle_goods(self) -> None:
        handling_time = self.get_clock().now() - self._handling_start_time
        if handling_time.nanoseconds / 1e9 < HANDLING_TIME_S:
            return

        self._is_carrying = not self._is_carrying
        if self._is_carrying:
            self.get_logger().info("Loaded goods, driving to the packing station")
            self._waypoints = list(ROUTE_TO_PACKING_STATION)
        else:
            self._delivery_count += 1
            self.get_logger().info(f"Delivered goods, total: {self._delivery_count}")
            self._waypoints = list(ROUTE_TO_SHELF)

    def publish_goods(self) -> None:
        marker = Marker()
        marker.header.frame_id = "base_link"
        marker.ns = "goods"
        marker.type = Marker.CUBE
        marker.action = Marker.ADD if self._is_carrying else Marker.DELETE
        marker.pose.position.z = 0.5
        marker.scale.x = marker.scale.y = marker.scale.z = 0.4
        marker.color.r, marker.color.g, marker.color.b = 0.85, 0.7, 0.45
        marker.color.a = 1.0
        self._marker_publisher.publish(MarkerArray(markers=[marker]))


def main(args: list[str] | None = None) -> None:
    try:
        with rclpy.init(args=args):
            rclpy.spin(DeliveryNode())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
