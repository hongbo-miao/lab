# ROS

## Warehouse Robot

A robot carries goods from a shelf to a packing station and goes back for more. When a person steps in front of it, it stops and waits until the path is clear.

<https://github.com/user-attachments/assets/62453e19-e814-4a50-b4da-ec665c7111ba>

```mermaid
flowchart LR
    S[warehouse_simulator_node] -- map, odom, scan --> L[localization_node]
    S -- scan --> C[collision_monitor_node]
    L -- position --> D[delivery_node]
    D -- cmd_vel_raw --> C
    C -- cmd_vel --> S
```

`warehouse_simulator_node` stands in for the real world, and the nodes run the usual robot loop:

- **Sense**: the simulator publishes the lidar scan (`scan`) and how far the wheels turned (`odom`). Real wheels slip, so `odom` drifts away from the true position
- **Perceive**: `localization_node` works out where the robot is on the map. `collision_monitor_node` turns the lidar points into one fact: is something in the stop zone? It doesn't recognize what it is
- **Decide**: `delivery_node` picks the direction and speed to the next stop. `collision_monitor_node` then blocks driving forward when something is in the stop zone, and all movement when lidar scans stop arriving
- **Act**: the final speed (`cmd_vel`) goes to the simulator, which moves the robot. On a real robot, that would be the motors

`localization_node` and `collision_monitor_node` are written in Rust with [`rclrs`](https://github.com/ros2-rust/ros2_rust), the other nodes are in Python.

The safety check is its own node, so it works no matter which node sends the commands. [Nav2](https://docs.nav2.org) has a collision monitor for the same reason.

### How the robot finds its position

`localization_node` is a small particle filter. It keeps 1,000 guesses of where the robot is, and repeats three steps on every lidar scan:

1. **Move**: move every guess by what the wheels report, each with a small random error
2. **Score**: draw the lidar points from each guess. When the guess is right, the points land on walls and shelves of the map
3. **Resample**: copy the good guesses and drop the bad ones

The average of the guesses is the position. A person is not on the map, so points on a person score badly for every guess and hardly change which one wins.

Nav2 does the same with [AMCL](https://docs.nav2.org/configuration/packages/configuring-amcl.html).

### Run

You need [ROS Lyrical](https://docs.ros.org/en/lyrical/Get-Started/Installation.html), [Rust](https://rustup.rs) and the [colcon plugins for Rust](https://github.com/ros2-rust/ros2_rust#prerequisites).

```sh
just ros2-launch
```

This builds the packages and opens RViz. The area in front of the robot is green when the path is clear and red when it is blocked.

The blue robot is the real position. The yellow arrows are the guesses, and the axes show how far the wheels have drifted. To give the robot a wrong start, click **2D Pose Estimate** and drag an arrow near it. When the guess is close enough, the red lidar points jump back onto the walls. When it is too far off, the robot stays lost.
