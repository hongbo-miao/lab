# Real to Sim to Real

## Core Idea

A robot arm pushes a puck so that it stops on a target that the arm can't reach. The arm has to let go at the right speed, and the right speed depends on how slippery the real table is.

```mermaid
flowchart LR
    A[Film a sliding puck] -->|real to sim| B[Measure the friction in Isaac Lab]
    B --> C[Practice 400,000 pushes in Isaac Lab]
    C -->|sim to real| D[Push on the real table]
```

There is no real robot here. The robot practices in [Isaac Lab](https://isaac-sim.github.io/IsaacLab), and a second simulator, [MuJoCo](https://mujoco.org), plays the real world. MuJoCo has its own way to calculate contacts, a friction that the training never gets to read, weaker motors, and a camera that is slightly wrong and slightly late. Testing in a second simulator is called sim-to-sim, and robotics teams often do it before they use a real robot.

```sh
just dev
```

It needs Linux and an NVIDIA GPU, because Isaac Lab practices on 4,096 tables at once. Without a display, use `xvfb-run --auto-servernum just dev`. The tests and `just measure` only use MuJoCo, so they also run on a Mac.

`just dev` films five slides, measures the friction, trains four policies and tests each one with 100 pushes in the "real" world. The slide videos, the policies and a video of each policy are saved in `output`.

## Results

The friction measured from the five videos was 0.175, and the hidden one is 0.17. A puck counts as on target when its center stops within 5 cm of the target's center:

| Friction in training | Pucks on target in the "real" world | Typical miss (median) |
| --- | --- | --- |
| Guessed (0.35) | 0 of 100 | 35.5 cm |
| Randomized over a wide range (0.1 to 0.5) | 0 of 100 | 21.6 cm |
| Measured | 51 of 100 | 4.9 cm |
| Measured, and everything else randomized | 73 of 100 | 4.3 cm |

Each row is one training with one random seed. A training took about 7 minutes on one NVIDIA RTX PRO 6000.

Most of the remaining misses come from the measurement, which is 3% off: the pucks stop a few centimeters too far. When the "real" friction is set to the measured 0.175, the last policy puts 94% of 1,000 pucks on target instead of 72%.

## How It Works

### 1. Real to Sim: Measure the Friction

`track_object` finds the blue puck in every video frame. The puck is 7 cm wide, so its size in the image tells how large a pixel is. `measure_friction` then slides thousands of pucks in the simulator at once, each with another friction and start speed, and keeps the one that moves most like the puck in the video. It looks closer around the best one two more times.

For one sliding object there is also a formula. A puck that starts at speed $v$ and has the friction $\mu$ stops after

```math
d = \frac{v^2}{2 \mu g}.
```

This is why a wrong guess hurts so much: a robot that believes in twice the friction pushes with twice the energy, and the puck slides twice as far. Matching a simulator to a video also works when there is no formula.

### 2. Practice in Sim

The policy is a small network. It sees where the puck, the hand and the target are, and 25 times per second it decides how to speed up the hand. It learns with PPO, a reinforcement learning method, from the [RSL-RL](https://github.com/leggedrobotics/rsl_rl) library: try 4,096 pushes, make the good ones more likely, repeat 100 times. The only reward comes when the puck has stopped, and it is higher the closer the puck is to the target.

### 3. Domain Randomization

Friction is only one difference between the two worlds. The real camera is 0.04 seconds late, and at 1.5 m/s the puck has moved 6 cm by then. A policy that has only practiced with a perfect camera steers too late, and its pucks stop about 4 cm to the side.

Randomization is the answer for everything that was not measured. Each of the 4,096 tables gets a different puck weight, motor strength, camera error and camera delay, so the policy learns to push in a way that works for all of them.

It does not replace the measurement. The arm can't feel the friction before it lets go, so a policy that has practiced on every kind of table can only push for an average one.

### Use Your Own Table

You can do the first step with a real object. Put a round object with a strong color, like a bottle cap, on a table. Film from straight above while you give it a push, one slide per video. Keep the phone still, film at normal speed (no slow motion), and keep the whole slide in the picture.

```sh
just measure slide_1.mov slide_2.mov --diameter-cm=3 --hue=220
```

`--hue` is the color of the object: 0 is red, 60 yellow, 120 green, 220 blue. Then set `friction` in `create_real_conditions` in `main.py` to your value and run `just dev` again, so that the "real" world slides like your table.

### What It Leaves Out

- MuJoCo is cleaner than reality: its table is perfectly flat, and the friction is the same everywhere and at every speed
- The robot gets the position of the puck, not a camera image
- The loop runs once. With a real robot, you would film the pushes that miss, improve the simulator and train again

### Things to Try

- Make the real world harder: change `camera_delay_steps` in `create_real_conditions` to 3, more than in training
- Train with a wrong `MEASUREMENT_ERROR`, or with fewer slides
- Give the robot a second push from where the puck stopped, so that it can learn from its first miss

### Where to Start Reading

1. `src/main.py`: the whole loop
2. `src/measurement/utils/measure_friction.py`: real to sim
3. `src/task/push_task.py`: what the robot sees and does
4. `src/practice/train_policy.py`: PPO
5. `src/world/isaac_world.py` and `src/world/mujoco_world.py`: the two simulators
