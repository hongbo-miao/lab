# Rocket Landing

## Core Idea

A rocket learns to land on a ship at sea. The game is made with [Godot](https://godotengine.org), and the agent learns by flying it many times. Nobody tells it how to fly: it steers the engine and gets a reward for coming closer, slower and more upright.

The video shows one flight before training and two after:

<https://github.com/user-attachments/assets/932a70f8-66e5-4862-95c2-faba50b2538d>

```mermaid
flowchart LR
    A[Godot flies 64 rockets] -- observations and rewards --> B[Python trains the network]
    B -- actions --> A
    B --> C[Godot flies with the trained network, without Python]
```

It learns with Proximal Policy Optimization (PPO) from [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3). For PPO written from scratch, see [Super Mario Bros](../super-mario-bros).

It needs Godot 4.8 as `godot` on the path. On macOS, use `brew install --cask godot`.

```sh
just dev
```

`just dev` trains the agent, tests it on 200 new flights and saves the network in `output/agent.json`. Then:

- `just play`: watch the agent fly
- `just play-yourself`: fly with Space for the engine and the arrow keys to steer

To see how the game is built, open `game/project.godot` in the Godot editor.

## Results

| | Untrained | Trained |
| --- | --- | --- |
| Landed | 0% of 200 flights | 99% of 200 flights |

During training, including the random tries that the agent uses to explore:

| Step | Landed |
| --- | --- |
| 163,840 | 0% |
| 491,520 | 30% |
| 819,200 | 46% |
| 983,040 | 73% |
| 1,474,560 | 93% |
| 2,949,120 | 98% |

Each row is the average of the last 100 flights. The 3 million steps took 5 minutes on a 4-core CPU, about 10,000 steps per second. A GPU isn't needed.

## How It Works

### What the Agent Sees and Does

| Part | Value |
| --- | --- |
| Observation | 15 numbers: position and velocity relative to the deck, tilt, spin, wind and fuel |
| Actions | Throttle, and tilting the engine up to 8 degrees in two directions |
| Decisions | 15 per second. The physics runs at 60 steps per second |
| Start | 59 to 89 m above the deck, falling at 10 to 20 m/s, with random position, tilt and wind |
| Landed | Touches the deck below 3 m/s down, 1.5 m/s sideways and 8 degrees of tilt |

### Reward

A reward only for landing would almost never be found by chance. So every state $s$ gets a score, which is higher when the rocket is closer (distance $d$), slower (speed $v$) and more upright (tilt $\theta$):

```math
\Phi(s) = -\left(\frac{d}{20} + \frac{v}{10} + 2 \theta\right).
```

The reward is how much the score improved, $r_t = \Phi(s_{t+1}) - \Phi(s_t)$, minus 0.3 per second, plus 10 for landing or minus 5 for crashing. An early version without the time cost and with a larger fuel tank hovered: flights lasted up to 3 times as long.

### Looking Far Enough Ahead

The discount factor $\gamma$ decides how much a reward counts when it comes later. A landing takes about 150 decisions, so it matters here: with $\gamma = 0.99$ the final reward shrinks to $0.99^{150} = 22\%$ at the start of a flight, and with $\gamma = 0.995$ to $47\%$. In a test with 32 rockets, 38% of the flights landed after 2.2 million steps with $0.99$, and 80% with $0.995$.

### How Godot and Python Talk

Python starts Godot without a window and connects over TCP. Every 4 physics steps, Godot sends the observations and rewards of all rockets, and waits for the actions. The messages are plain 32-bit floats. With `--fixed-fps`, Godot doesn't wait for real time, so the game runs as fast as the CPU allows.

### Where to Start Reading

1. `game/rocket.gd`: the engine and the physics
2. `game/arena.gd`: observations, reward and landing rules
3. `game/game.gd`: human, agent and training modes
4. `src/environment/rocket_landing_environment.py`: the Python side of the connection
5. `src/training/utils/train_agent.py`: PPO
