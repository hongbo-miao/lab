# Heuristic Learning

## Core Idea

A robot can learn in two places:

- **In a neural network**: run the robot many times, and change the numbers (weights) a little each time. This is how reinforcement learning such as PPO works
- **In a program**: a coding agent runs the robot, reads what went wrong, and rewrites the code. This is called [heuristic learning](https://trinkle23897.github.io/learning-beyond-gradients/)

```mermaid
flowchart LR
    R[Run the program 200 times] --> F[Read the failures]
    F --> E[Edit the code]
    E --> R
```

Here, both learn the same task in [MuJoCo](https://mujoco.org): a two-joint arm pushes a box onto a target with its finger, and has to turn it the right way. The question is which one **generalizes**: what still works when something changes?

It runs on a CPU, on macOS and Linux.

```sh
just dev
```

- `just dev`: run all 8 versions of the program, test the last one on conditions it never saw, and save `versions.gif` in `output`. It takes about 2 minutes, or 4 with PPO
- `just train`: train PPO 3 times, in about 25 minutes on 4 cores. After that, `just dev` also tests PPO
- `just practice --version 5`: show what the agent reads after a round

## What the Agent Learned

Each round is one file in `src/program/versions`. Every version runs on the same 200 practice tables:

| Version | On the target | What the agent saw in the failures, and changed |
| --- | --- | --- |
| 1 | 21 | First try: get behind the box and push |
| 2 | 3 | The box arrives turned the wrong way, so turn it first. **Worse**: the finger bumps into the box on its way |
| 3 | 168 | Walk around the box |
| 4 | 148 | Too slow, it turns and pushes in separate steps. Predict what each push does, and take the best. **Worse**: it now pushes too hard near the target |
| 5 | 192 | Push slowly near the target |
| 6 | 178 | The finger gets stuck near the shoulder, so avoid places out of reach. **Worse**: it turns back halfway around the box |
| 7 | 193 | Choose one way around and keep to it |
| 8 | 200 | Never push the box close to the shoulder, and stop once it is good enough |

Three of the seven changes made it worse. But each of these failures was easy to see, and pointed to the next change.

## The Key Math: What Does a Push Do?

Since version 4, the program predicts every push with one small formula. Push with the finger for a length $s$, at a distance $d$ from the center line of the box:

```math
\text{move} = \frac{s}{1 + d^2 / r^2}, \quad
\text{turn} = \frac{d}{r^2} \cdot \text{move}
```

$r$ is how far from its center the box rubs on the table, here 4.7 cm. For a push of 2 cm:

| Where | Move | Turn |
| --- | --- | --- |
| In the middle, $d = 0$ | 2.0 cm | 0 degrees |
| Near the end, $d = 4.5$ cm | 1.0 cm | 12 degrees |

So a push in the middle moves the box, and a push near the end mostly turns it. The program tries 24 places around the box in its head, and picks the one that ends closest to the target.

## Does It Generalize?

Both learned only on the practice conditions. The conditions below were fixed before the first version was written, and each was tested with 500 new tables:

| | Program | PPO, average of 3 | PPO, each |
| --- | --- | --- | --- |
| Same as practice | 99.8% | 90.5% | 86, 92, 93 |
| **New places**, to the side of the robot | 99.6% | 35.7% | 17, 52, 38 |
| **Noisy camera**, off by about 1 cm and 5 degrees | 84.4% | 82.0% | 73, 90, 83 |
| **Late camera**, by 0.1 seconds | 99.8% | 30.2% | 28, 33, 30 |
| **Slippery table**, a quarter of the friction | 99.8% | 37.9% | 36, 32, 46 |
| **Bigger, heavier box** | 87.2% | 58.3% | 59, 58, 58 |
| **Longer forearm**, by 5 cm | 1.2% | 0.7% | 0, 0, 2 |
| Longer forearm, and told its length | 99.0% | 88.7% | 86, 92, 89 |

- **A rule generalizes when it describes the real geometry.** "Get behind the box" is true everywhere on the table. The network only learned it for the places where it practiced
- **Noise is the weak spot.** The program lost about 15 points, the network about 9, and the best network beat the program. With a noisy camera, the program keeps changing its mind about where to push, and walks back and forth
- **A wrong number breaks everything.** The length of the forearm is written in the code, and PPO gets its finger position from the same number. With the wrong length, both miss. Changing that one number repaired both, without learning again

### What It Cost

| | Program | PPO |
| --- | --- | --- |
| Practice, simulator steps | 480,000 (8 rounds) | 10,000,000 for each run |
| What it also needs | A coding agent that knows some physics | A reward, and settings that work |
| To run, per decision | 0.19 ms | 0.19 ms |

### Don't Read Too Much Into It

- This task suits a program: the camera already says where the box is. With raw images, a network would be needed
- It is one program by one agent (Claude). Another attempt could end better or worse
- The same agent also wrote the test conditions, so it knew them. It changed the program only because of failures in practice
- PPO was still improving slowly when it stopped. Practicing with noise, delays and different tables (domain randomization) would likely make it much more robust
- Others found a different picture on other robots. In [one test](https://github.com/EZfan/hl-policy-audit), noise left a humanoid's program 6% of its score, and the network 74%. When the actions came late, the programs did better on 6 of 11 robots

### Things to Try

- Ask a coding agent for the next round: "Run `just practice`, read the failures, and write `version_9.py`. Don't look at `UNSEEN_CONDITIONS`." Add noise to `PRACTICE` in `src/evaluation/constants.py` first, so that there is something left to learn
- Train PPO with a noisy camera, and see whether it also gets better in new places

### Where to Start Reading

1. `src/program/versions/version_1.py`, then compare each version with the next one
2. `src/evaluation/utils/describe_failures.py`: what the agent reads
3. `src/evaluation/constants.py`: the unseen conditions
4. `src/training/utils/train_policy.py`: PPO
