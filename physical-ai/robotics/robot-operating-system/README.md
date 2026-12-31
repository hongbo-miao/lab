# ROS

## Warehouse Robot

A robot carries goods from a shelf to a packing station and goes back for more. When a person steps in front of it, it stops and waits until the path is clear.

<https://github.com/user-attachments/assets/62453e19-e814-4a50-b4da-ec665c7111ba>

```mermaid
flowchart LR
    S[warehouse_simulator_node] -- odom --> D[delivery_node]
    S -- scan --> C[collision_monitor_node]
    D -- cmd_vel_raw --> C
    C -- cmd_vel --> S
```

`warehouse_simulator_node` stands in for the real world, and the nodes run the usual robot loop:

- **Sense**: the simulator publishes the lidar scan (`scan`) and the robot's position (`odom`)
- **Perceive**: `collision_monitor_node` turns the lidar points into one fact: is something in the stop zone? It doesn't recognize what it is
- **Decide**: `delivery_node` picks the direction and speed to the next stop. `collision_monitor_node` then blocks driving forward when something is in the stop zone, and all movement when lidar scans stop arriving
- **Act**: the final speed (`cmd_vel`) goes to the simulator, which moves the robot. On a real robot, that would be the motors

`collision_monitor_node` is written in Rust with [`rclrs`](https://github.com/ros2-rust/ros2_rust), the other nodes are in Python.

The safety check is its own node, so it works no matter which node sends the commands. [Nav2](https://docs.nav2.org) has a collision monitor for the same reason.

You need [ROS Lyrical](https://docs.ros.org/en/lyrical/Get-Started/Installation.html), [Rust](https://rustup.rs) and the [colcon plugins for Rust](https://github.com/ros2-rust/ros2_rust#prerequisites).

```sh
just ros2-launch
```

This builds the packages and opens RViz. The area in front of the robot is green when the path is clear and red when it is blocked.
