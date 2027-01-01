import math

import numpy as np
import rclpy
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import LaserScan
from tf2_ros import TransformBroadcaster
from visualization_msgs.msg import Marker, MarkerArray

STEP_S = 0.05
SCAN_PERIOD_S = 0.1
COMMAND_TIMEOUT_S = 0.5

# Boxes are (min x, min y, max x, max y) in meters
ROOM = (0.0, 0.0, 12.0, 8.0)
SHELVES = (
    (2.5, 2.2, 5.3, 3.2),
    (6.7, 2.2, 9.5, 3.2),
    (2.5, 5.8, 5.3, 6.8),
    (6.7, 5.8, 9.5, 6.8),
)

ROBOT_START = (4.0, 1.2, math.pi)
ROBOT_RADIUS_M = 0.3

PERSON_X_M = 6.0
# Meets the robot on the first trip
PERSON_START_Y_M = 3.6
PERSON_MIN_Y_M = 1.9
PERSON_MAX_Y_M = 7.4
PERSON_RADIUS_M = 0.25
PERSON_SPEED_M_S = 0.5

BEAM_COUNT = 360
MAX_RANGE_M = 15.0
RANGE_NOISE_M = 0.02

# Real wheels slip, so they report a bit more than the robot really moves
WHEEL_DRIFT = 1.03
WHEEL_NOISE = 0.1

MAP_RESOLUTION_M = 0.05
MAP_MARGIN_M = 0.25
MAP_UNKNOWN = -1
MAP_FREE = 0
MAP_OCCUPIED = 100


def get_box_distances(
    box: tuple[float, float, float, float],
    x: float,
    y: float,
    angles: np.ndarray,
) -> np.ndarray:
    # Add a tiny angle so that no beam is exactly parallel to a side
    directions_x = np.cos(angles + 1e-9)
    directions_y = np.sin(angles + 1e-9)
    side_x = np.sort([(box[0] - x) / directions_x, (box[2] - x) / directions_x], axis=0)
    side_y = np.sort([(box[1] - y) / directions_y, (box[3] - y) / directions_y], axis=0)
    near = np.maximum(side_x[0], side_y[0])
    far = np.minimum(side_x[1], side_y[1])
    # Inside the box, such as the room, the beam hits the far side
    distances = np.where(near > 0.0, near, far)
    return np.where((far >= near) & (far > 0.0), distances, np.inf)


def get_circle_distances(
    circle_x: float,
    circle_y: float,
    radius: float,
    x: float,
    y: float,
    angles: np.ndarray,
) -> np.ndarray:
    along = (circle_x - x) * np.cos(angles) + (circle_y - y) * np.sin(angles)
    across = (circle_x - x) * np.sin(angles) - (circle_y - y) * np.cos(angles)
    half_chord = np.sqrt(np.maximum(radius**2 - across**2, 0.0))
    is_hit = (np.abs(across) <= radius) & (along > 0.0)
    return np.where(is_hit, along - half_chord, np.inf)


def is_in_box(
    box: tuple[float, float, float, float],
    margin: float,
    x: np.ndarray,
    y: np.ndarray,
) -> np.ndarray:
    return (
        (x > box[0] - margin)
        & (y > box[1] - margin)
        & (x < box[2] + margin)
        & (y < box[3] + margin)
    )


def create_map() -> OccupancyGrid:
    # Like a map made with a lidar, it only shows the outside of walls and shelves
    x, y = np.meshgrid(
        np.arange(-MAP_MARGIN_M, ROOM[2] + MAP_MARGIN_M, MAP_RESOLUTION_M),
        np.arange(-MAP_MARGIN_M, ROOM[3] + MAP_MARGIN_M, MAP_RESOLUTION_M),
    )
    x += MAP_RESOLUTION_M / 2
    y += MAP_RESOLUTION_M / 2
    cells = np.full(x.shape, MAP_UNKNOWN, dtype=np.int8)
    cells[is_in_box(ROOM, MAP_RESOLUTION_M, x, y)] = MAP_OCCUPIED
    cells[is_in_box(ROOM, 0.0, x, y)] = MAP_FREE
    for shelf in SHELVES:
        cells[is_in_box(shelf, 0.0, x, y)] = MAP_OCCUPIED
        cells[is_in_box(shelf, -MAP_RESOLUTION_M, x, y)] = MAP_UNKNOWN

    grid = OccupancyGrid()
    grid.header.frame_id = "map"
    grid.info.resolution = MAP_RESOLUTION_M
    grid.info.height, grid.info.width = cells.shape
    grid.info.origin.position.x = -MAP_MARGIN_M
    grid.info.origin.position.y = -MAP_MARGIN_M
    grid.data = cells.flatten().tolist()
    return grid


class WarehouseSimulatorNode(Node):
    def __init__(self) -> None:
        super().__init__("warehouse_simulator_node")
        self._x, self._y, self._yaw = ROBOT_START
        # The wheels only know how far the robot moved since it was turned on
        self._odom_x, self._odom_y, self._odom_yaw = 0.0, 0.0, 0.0
        self._random = np.random.default_rng(seed=42)
        self._person_y = PERSON_START_Y_M
        self._person_direction = 1.0
        self._command = Twist()
        self._command_time = self.get_clock().now()

        self._odometry_publisher = self.create_publisher(Odometry, "odom", 10)
        self._scan_publisher = self.create_publisher(LaserScan, "scan", 10)
        self._marker_publisher = self.create_publisher(MarkerArray, "markers", 10)
        self._map_publisher = self.create_publisher(
            OccupancyGrid,
            "map",
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
        )
        self._map_publisher.publish(create_map())
        self._transform_broadcaster = TransformBroadcaster(self)
        self.create_subscription(Twist, "cmd_vel", self.receive_command, 10)
        self.create_timer(STEP_S, self.step)
        self.create_timer(SCAN_PERIOD_S, self.publish_scan)
        self.create_timer(SCAN_PERIOD_S, self.publish_markers)

    def receive_command(self, message: Twist) -> None:
        self._command = message
        self._command_time = self.get_clock().now()

    def step(self) -> None:
        # Like a real robot base, stop when commands stop arriving
        command_age_s = (self.get_clock().now() - self._command_time).nanoseconds / 1e9
        if command_age_s > COMMAND_TIMEOUT_S:
            self._command = Twist()

        self._yaw += self._command.angular.z * STEP_S
        self._x += self._command.linear.x * math.cos(self._yaw) * STEP_S
        self._y += self._command.linear.x * math.sin(self._yaw) * STEP_S
        self.measure_wheels()
        self.move_person()
        self.publish_odometry()

    def measure_wheels(self) -> None:
        speed, turn_speed = self._random.normal(
            WHEEL_DRIFT,
            WHEEL_NOISE,
            size=2,
        ) * (self._command.linear.x, self._command.angular.z)
        self._odom_yaw += turn_speed * STEP_S
        self._odom_x += speed * math.cos(self._odom_yaw) * STEP_S
        self._odom_y += speed * math.sin(self._odom_yaw) * STEP_S

    def move_person(self) -> None:
        # Let a robot that is already passing go first
        is_robot_passing = abs(self._x - PERSON_X_M) < 0.9
        distance_y = (self._y - self._person_y) * self._person_direction
        if is_robot_passing and 0.7 < distance_y < 1.0:
            return

        self._person_y += self._person_direction * PERSON_SPEED_M_S * STEP_S
        if self._person_y >= PERSON_MAX_Y_M:
            self._person_direction = -1.0
        elif self._person_y <= PERSON_MIN_Y_M:
            self._person_direction = 1.0

    def publish_odometry(self) -> None:
        odometry = Odometry()
        odometry.header.stamp = self.get_clock().now().to_msg()
        odometry.header.frame_id = "odom"
        odometry.child_frame_id = "base_link"
        odometry.pose.pose.position.x = self._odom_x
        odometry.pose.pose.position.y = self._odom_y
        odometry.pose.pose.orientation.z = math.sin(self._odom_yaw / 2)
        odometry.pose.pose.orientation.w = math.cos(self._odom_yaw / 2)
        odometry.twist.twist = self._command
        self._odometry_publisher.publish(odometry)

        transform = TransformStamped()
        transform.header = odometry.header
        transform.child_frame_id = odometry.child_frame_id
        transform.transform.translation.x = self._odom_x
        transform.transform.translation.y = self._odom_y
        transform.transform.rotation = odometry.pose.pose.orientation
        self._transform_broadcaster.sendTransform(transform)

    def publish_scan(self) -> None:
        angles = np.linspace(-math.pi, math.pi, BEAM_COUNT, endpoint=False)
        world_angles = angles + self._yaw
        distances = [
            get_box_distances(box, self._x, self._y, world_angles)
            for box in (ROOM, *SHELVES)
        ]
        distances.append(
            get_circle_distances(
                PERSON_X_M,
                self._person_y,
                PERSON_RADIUS_M,
                self._x,
                self._y,
                world_angles,
            ),
        )

        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = "base_link"
        scan.angle_min = -math.pi
        scan.angle_increment = 2 * math.pi / BEAM_COUNT
        scan.angle_max = scan.angle_min + scan.angle_increment * (BEAM_COUNT - 1)
        scan.scan_time = SCAN_PERIOD_S
        scan.range_min = 0.05
        scan.range_max = MAX_RANGE_M
        ranges = np.min(distances, axis=0)
        ranges += self._random.normal(0.0, RANGE_NOISE_M, size=BEAM_COUNT)
        scan.ranges = ranges.astype(np.float32).tolist()
        self._scan_publisher.publish(scan)

    def publish_markers(self) -> None:
        markers = [
            self.create_marker(
                marker_id,
                Marker.CUBE,
                ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, 0.75),
                (box[2] - box[0], box[3] - box[1], 1.5),
                (0.55, 0.4, 0.25),
            )
            for marker_id, box in enumerate(SHELVES)
        ]
        person_size = 2 * PERSON_RADIUS_M
        markers.append(
            self.create_marker(
                len(markers),
                Marker.CYLINDER,
                (PERSON_X_M, self._person_y, 0.85),
                (person_size, person_size, 1.7),
                (0.95, 0.6, 0.1),
            ),
        )
        robot_size = 2 * ROBOT_RADIUS_M
        robot = self.create_marker(
            len(markers),
            Marker.CYLINDER,
            (self._x, self._y, 0.15),
            (robot_size, robot_size, 0.3),
            (0.15, 0.45, 0.85),
        )
        # See-through, so the guesses below it stay visible
        robot.color.a = 0.4
        markers.append(robot)
        self._marker_publisher.publish(MarkerArray(markers=markers))

    def create_marker(
        self,
        marker_id: int,
        marker_type: int,
        position: tuple[float, float, float],
        size: tuple[float, float, float],
        color: tuple[float, float, float],
    ) -> Marker:
        marker = Marker()
        marker.header.frame_id = "map"
        marker.ns = "warehouse"
        marker.id = marker_id
        marker.type = marker_type
        marker.pose.position.x, marker.pose.position.y, marker.pose.position.z = (
            position
        )
        marker.scale.x, marker.scale.y, marker.scale.z = size
        marker.color.r, marker.color.g, marker.color.b = color
        marker.color.a = 1.0
        return marker


def main(args: list[str] | None = None) -> None:
    try:
        with rclpy.init(args=args):
            rclpy.spin(WarehouseSimulatorNode())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
