from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

PACKAGE_NAME = "warehouse_robot"


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "rviz",
                default_value="true",
                description="Open RViz",
            ),
            Node(package=PACKAGE_NAME, executable="warehouse_simulator_node"),
            Node(
                package="localization",
                executable="localization_node",
                # A rough start position, off by about 0.6 m and 17 degrees
                parameters=[{"start_x": 4.5, "start_y": 1.5, "start_yaw": 2.84}],
            ),
            Node(package="collision_monitor", executable="collision_monitor_node"),
            Node(package=PACKAGE_NAME, executable="delivery_node"),
            Node(
                package="rviz2",
                executable="rviz2",
                arguments=[
                    "--display-config",
                    PathJoinSubstitution(
                        [
                            FindPackageShare(PACKAGE_NAME),
                            "rviz",
                            "warehouse_robot.rviz",
                        ],
                    ),
                ],
                condition=IfCondition(LaunchConfiguration("rviz")),
            ),
        ],
    )
