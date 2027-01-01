# ROS

## Warehouse Robot

A robot carries goods from a shelf to a packing station and goes back for more. It finds its own position with a lidar, and stops when a person steps in front of it.

<https://github.com/user-attachments/assets/d94c05a3-0185-4067-8df4-b1008feae676>

| In the video | Meaning |
| --- | --- |
| Blue robot | Where the robot really is |
| Red dots | Lidar points: where each laser beam hit something |
| Yellow arrows | The robot's guesses of where it is |
| Axes | The position the wheels report, which drifts away over time |
| Green or red area | The stop zone: green is clear, red is blocked |

### Run

You need [ROS Lyrical](https://docs.ros.org/en/lyrical/Get-Started/Installation.html), [Rust](https://rustup.rs) and the [colcon plugins for Rust](https://github.com/ros2-rust/ros2_rust#prerequisites).

```sh
just ros2-launch
```

This builds the packages and opens RViz.

To see the robot correct itself, give it a wrong start: click **2D Pose Estimate** and drag an arrow near the robot. The red dots jump back onto the walls. If the arrow is too far off, the robot stays lost.

### How it works

```mermaid
flowchart LR
    S[warehouse_simulator_node] -- map, odom, scan --> L[localization_node]
    S -- scan --> C[collision_monitor_node]
    L -- position --> D[delivery_node]
    D -- cmd_vel_raw --> C
    C -- cmd_vel --> S
```

| Node | Job | Language |
| --- | --- | --- |
| `warehouse_simulator_node` | Stands in for the real world: moves the robot, and publishes the lidar scan (`scan`) and the wheel movement (`odom`) | Python |
| `localization_node` | Works out where the robot is on the map | Rust |
| `delivery_node` | Picks the direction and speed to the next stop | Python |
| `collision_monitor_node` | Blocks driving forward when something is in the stop zone, and all movement when lidar scans stop arriving | Rust |

The safety check is its own node, so it works no matter which node sends the commands. The Rust nodes use [`rclrs`](https://github.com/ros2-rust/ros2_rust).

### How the robot finds its position

Wheels slip, so counting wheel turns alone gets more wrong over time. The lidar fixes that with a particle filter: keep 1,000 guesses of the position, and let the lidar pick the good ones.

![Bad and good guesses, and 1,000 guesses closing in on the robot](https://github.com/user-attachments/assets/6c51145f-9323-4ddf-ad3e-77c5f21ce436)

Every lidar scan repeats three steps:

1. **Move** every guess by what the wheels report, plus a small random error
2. **Score** every guess: draw the lidar points from it, and check how close they land to the walls and shelves
3. **Resample**: copy the good guesses and drop the bad ones

The average of the guesses is the position.

### Key math

**Score.** Point $i$ lands $d_i$ meters from the nearest wall or shelf. The smaller the distances, the higher the weight $w$ of the guess:

```math
w = \prod_{i=1}^{36} e^{-d_i^2 / 2\sigma^2}
\quad\Longleftrightarrow\quad
\log w = -\sum_{i=1}^{36} \frac{d_i^2}{2\sigma^2}
```

A scan has 360 points, and the score uses every tenth one, so 36. $\sigma = 0.2$ m is how much error to expect. The code adds logarithms, because multiplying many small numbers would end up at zero.

For example:

| Every point is off by | $\log w$ |
| --- | --- |
| 5 cm | -1.1 |
| 20 cm | -18 |

The first guess is about 20 million times more likely, so bad guesses disappear within one or two scans.

A person is not on the map, so points on a person miss for every guess. Each distance counts as 1 m at most, so those points can't ruin a good guess.

**Resample.** Out of $N = 1000$ guesses, guess $j$ is copied about this many times:

```math
N \frac{w_j}{\sum_k w_k}
```

**Why it works.** This is Bayes' rule. The new belief in a position $x_t$ is how well it explains the scan $z_t$, times the belief before the scan:

```math
\underbrace{p(x_t \mid z_{1:t})}_{\text{new belief}} \propto \underbrace{p(z_t \mid x_t)}_{\text{score}} \; \underbrace{p(x_t \mid z_{1:t-1})}_{\text{belief after moving}}
```

The guesses stand in for the belief: many guesses in one place mean the robot is probably there.

[Nav2](https://docs.nav2.org), the standard ROS navigation stack, has both parts too: [AMCL](https://docs.nav2.org/configuration/packages/configuring-amcl.html) for the position, and a collision monitor.
