# ROS

## Warehouse Robot

A robot carries goods from a shelf to a packing station and goes back for more. When a person steps in front of it, it stops and waits until the path is clear.

<https://github.com/user-attachments/assets/d94c05a3-0185-4067-8df4-b1008feae676>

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

#### Key math

The filter follows Bayes' rule. The new belief in a position $x$ is how well $x$ explains the scan, times the belief after moving:

```math
\underbrace{p(x_t \mid z_{1:t})}_{\text{new belief}} \propto \underbrace{p(z_t \mid x_t)}_{\text{score}} \; \underbrace{p(x_t \mid z_{1:t-1})}_{\text{belief after moving}}
```

Here $x_t$ is the position and direction at time $t$, and $z_t$ is the lidar scan.

**Score.** Each of the 36 lidar points used per scan lands $d_i$ meters from the nearest wall or shelf on the map. Assume this error follows a bell curve with width $\sigma = 0.2$ m, and that the points are independent. Then the weight $w$ of a guess is a product, which the code computes as a sum of logarithms so that it doesn't shrink to zero:

```math
w = \prod_{i=1}^{36} e^{-d_i^2 / 2\sigma^2}
\quad\Longleftrightarrow\quad
\log w = -\sum_{i=1}^{36} \frac{d_i^2}{2\sigma^2}
```

Small differences add up quickly. If every point is 5 cm off, $\log w \approx -1.1$. If every point is 20 cm off, $\log w = -18$. The first guess is about 20 million times more likely, so one or two scans are enough to drop the bad guesses.

The distance is capped at $d_i \le 1$ m, so a person who is not on the map can only lower a score by a limited amount.

**Resample.** The belief has no simple formula, so the guesses stand in for it: many guesses in one place mean a high probability there. Out of $N = 1000$ guesses, guess $j$ is copied about this many times:

```math
N \frac{w_j}{\sum_k w_k}
```

Nav2 does the same with [AMCL](https://docs.nav2.org/configuration/packages/configuring-amcl.html).

### Run

You need [ROS Lyrical](https://docs.ros.org/en/lyrical/Get-Started/Installation.html), [Rust](https://rustup.rs) and the [colcon plugins for Rust](https://github.com/ros2-rust/ros2_rust#prerequisites).

```sh
just ros2-launch
```

This builds the packages and opens RViz. The area in front of the robot is green when the path is clear and red when it is blocked.

The blue robot is the real position. The yellow arrows are the guesses, and the axes show how far the wheels have drifted. To give the robot a wrong start, click **2D Pose Estimate** and drag an arrow near it. When the guess is close enough, the red lidar points jump back onto the walls. When it is too far off, the robot stays lost.
