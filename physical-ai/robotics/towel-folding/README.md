# Towel Folding

## Core Idea

A robot arm folds a towel after watching 200 demonstrations. Nobody tells it where the towel is or what a corner is: it gets a camera image and learns which commands to give. This is called imitation learning, or behavior cloning.

```mermaid
flowchart LR
    A[Script folds 200 towels] --> B[Images and commands]
    B --> C[Train the policy]
    C --> D[Policy folds new towels]
```

The robot, the table and the cloth are simulated in [MuJoCo](https://mujoco.org). It runs on macOS (Apple silicon) and Linux, and a GPU is optional.

```sh
just dev
```

On Linux without a display, use `xvfb-run --auto-servernum just dev`.

`just dev` records the demonstrations, trains two policies, tests both on 50 new towels and records videos. Results are saved in `output`:

- `regression.mp4` and `flow_matching.mp4`: each policy folding the same towel
- `regression.pt` and `flow_matching.pt`: the trained policies
- `demonstrations.npz`: the demonstrations. Delete this file after changing the simulation or the script

`just fold` folds again with a saved policy. `just fold --seed=3007` puts the towel in another place, and `just fold --kind=regression` uses the other policy.

## Results

The towel lies in a new place and at a new angle in each of the 50 tests. A towel counts as folded when the two corners are at most 6 cm apart (34 cm when flat) and it covers at most 60% of its flat area (50% is a perfect fold).

Each row is the average of four trainings with different random seeds:

| Policy | Demonstrations | Towels folded | Range |
| --- | --- | --- | --- |
| Flow matching | 200, from both corners | 36 of 50 | 31 to 42 |
| Regression | 200, from both corners | 14 of 50 | 8 to 24 |
| Regression | 110, from the left corner only | 43 of 50 | 41 to 45 |

`just dev` trains the first two rows once, with one seed. The whole run took 5 minutes on a MacBook Pro with an M5 Pro, about 2 minutes of training per policy.

## How It Works

### 1. Demonstrations

`plan_fold` knows the true position of the towel and writes down the moves: go to a corner, close the fingers, carry the corner over in an arc and let go. On a real robot, a person would steer the arm instead.

Each demonstration has 64 steps, 10 per second. A step stores what the policy will be allowed to see and what it should do:

- **Observation**: a 96 x 96 camera image and the state of the gripper
- **Command**: where the gripper should go (x, y, z), its angle and how far to open the fingers

Half of the demonstrations start from the left corner and half from the right one, like two people with different habits. Both are correct, and this is what makes the task interesting.

### 2. The Network

A small convolutional network turns the image into 32 points of interest (a spatial softmax), such as the corners of the towel. A few linear layers turn the points and the gripper state into commands.

The network predicts the next 16 commands at once, called an action chunk. The robot does the first 8, looks again and plans again. With single commands, small errors would add up faster and the arm could change its mind at every step.

### 3. Regression: The Average of Two Good Answers

The simplest way to train is to make the predicted commands $\hat{a}$ close to the demonstrated commands $a$:

```math
L = \lVert \hat{a} - a \rVert^2.
```

The best answer to this loss is the average. When half of the demonstrations go left and half go right, the average lies between the two corners, where there is nothing to grab.

The last row of the table supports this: when all demonstrations start from the left corner, the same network folds most towels, even with fewer demonstrations. If you can control how the demonstrations are recorded, one consistent habit is the simplest fix.

### 4. Flow Matching: Pick One

Flow matching starts with random noise $\epsilon$ and learns how to move it to a demonstrated chunk $a$. Training mixes the two at a random time $t$ between 0 and 1, and the network learns the direction from one to the other:

```math
x_t = (1 - t) \epsilon + t a, \quad
L = \lVert v(x_t, t, \text{observation}) - (a - \epsilon) \rVert^2.
```

To act, the policy draws new noise and follows $v$ in 10 small steps. Some noise ends at "left" and some at "right", but not in between. Policies such as [π₀](https://arxiv.org/abs/2410.24164) use the same idea with a much larger network.

### What It Leaves Out

- The network has only seen this simulator, so it would not work on a real robot
- The towel always starts flat. Crumpled clothes are much harder
- An invisible point pulls the arm, so there is no control of the single joints
- The fingertips can reach slightly into the table, as if it had a soft mat. This makes it easier to get under the towel

### Things to Try

- Change `STEPS_PER_PLAN` in `fold_towel.py` to 1 or 16, and run `just fold` again
- Train with fewer demonstrations: change `TRAINING_SEEDS` in `main.py`, delete `output/demonstrations.npz` and run `just dev`
- Turn the towel further than in training by changing `MAX_YAW_RAD` in `towel_placement.py`, and run `just fold` without training again

### Where to Start Reading

1. `src/demonstration/utils/plan_fold.py`: the script that the policy copies
2. `src/policy/networks/policy_network.py`: the network and both losses
3. `src/policy/utils/train_policy.py`
4. `src/evaluation/utils/fold_towel.py`: look, plan, move, repeat
5. `src/simulation/towel_simulation.py`
