#!/usr/bin/env bash
set -e

colcon build --packages-up-to warehouse_robot
source install/setup.bash
ros2 launch warehouse_robot warehouse_robot.launch.py
