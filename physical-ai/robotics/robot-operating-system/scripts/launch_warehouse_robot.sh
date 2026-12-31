#!/usr/bin/env bash
set -e

colcon build --packages-select=warehouse_robot
source install/setup.bash
ros2 launch warehouse_robot warehouse_robot.launch.py
