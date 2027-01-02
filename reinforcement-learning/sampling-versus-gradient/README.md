# Sampling versus Gradient

<https://github.com/user-attachments/assets/fdca0d5d-d85b-4c2c-a671-99b31de10c16>

## Core Idea

There are two ways to improve a robot's movement:

- **Sampling**: try random actions, and do more of what scored well
- **Gradient**: calculate how each action should change to score better. This needs physics that can be differentiated: either a simulator's equations, or a network that learned to imitate them (a world model)

That makes three methods. Here, all three learn to balance a pole on a cart, by pushing the cart left or right 25 times per second:

| | Sampling (PPO) | Gradient (differentiable simulator) | Gradient (world model) |
| --- | --- | --- | --- |
| Type | Sampling | Gradient | Gradient |
| Idea | Try random pushes, and do more of what went well | Calculate through the simulator's equations | Learn a copy of the simulator, then calculate through the copy |
| What is trained | Policy and critic | Policy | Policy and world model |
| Needs to know the equations | No | Yes | No |
| Example | PPO | [SHAC](https://arxiv.org/abs/2204.07137) | [Dreamer](https://arxiv.org/abs/2301.04104), [SuperMimic](https://arxiv.org/abs/2610.28480) |

### Who Is Who

| | Job | Learns? |
| --- | --- | --- |
| Policy | Decides what to do: sees the cart and the pole, and chooses a push | Yes, in all three methods |
| Simulator | The world: a few physics equations written in code. The same push from the same state always gives the same result | No, it is already correct |
| World model | Predicts what happens next. A network that imitates the simulator | Yes |
| Critic | Guesses how good a situation is | Yes |

PPO is none of these. It is a way to train a policy. After training, only the policy is needed to drive the cart.

There is no real cart here, so the simulator plays the role of the real world. A real robot has no exact equations, and many simulators can't be differentiated. A network always can, which is why a world model is useful.

It runs on a CPU, on macOS and Linux.

```sh
just push
just dev
```

- `just push`: the whole idea with a single number, in a second. Start here
- `just dev`: the cart and pole, in about 9 minutes. It saves `three-ways.gif` and `learning-curve.png` in `output`

## The Key Math, With One Push

Push a box so that it stops at 6 m. In the simulator, it slides 2 m for each unit of push. The cost is how far off it is, squared:

```math
\text{cost} = (2 \cdot \text{push} - 6)^2
```

The first push is 0, so the box stays at 0 m and the cost is 36. How should the push change?

- **Sampling**: try 8 random pushes and keep the best one. It works without knowing anything, but most samples are wasted
- **Gradient (differentiable simulator)**: the gradient is the slope of the cost. It says which way to go, and how strongly:

  ```math
  \frac{d \, \text{cost}}{d \, \text{push}} = 2 \cdot (\text{distance} - 6) \cdot 2 = 2 \cdot (0 - 6) \cdot 2 = -24
  ```

  Move against the gradient in a small step: $0 - 0.1 \cdot (-24) = 2.4$. The box now slides to 4.8 m, after one step
- **Gradient (world model)**: nobody tells it the 2. It pushes twice, measures, and guesses 1.8. That guess is its world model. The gradient becomes $-21.6$, a bit wrong but in the right direction

This is what `just push` prints:

| Distance after each step | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Sampling, 8 samples per step | 1.32 | 2.17 | 5.36 | 6.02 | 6.02 |
| Gradient (differentiable simulator) | 4.80 | 5.76 | 5.95 | 5.99 | 6.00 |
| Gradient (world model) | 4.32 | 5.53 | 5.87 | 5.96 | 5.99 |

The gradient from a world model doesn't have to be perfect. It has to point the right way.

## From One Push to a Pole

Now a small network (the policy) chooses every push, and each push changes everything that comes after it.

```mermaid
flowchart LR
    S[Cart and pole] --> P[Policy<br>chooses a push]
    P --> T[Sampling, PPO<br>simulator, random pushes]
    P --> R[Gradient, differentiable simulator<br>known equations]
    P --> W[Gradient, world model<br>learned network]
    T -- "was it better than expected?" --> U[Improve the policy]
    R -- gradient --> U
    W -- gradient --> U
```

### Sampling (PPO)

A second network, the critic, guesses the score. If it expected 10 and the episode got 12, the advantage is $+2$, and the pushes of that episode become more likely. This is PPO, explained in [Super Mario Bros](../super-mario-bros).

### Gradient (Differentiable Simulator)

The gradient passes backward through every step, and each step multiplies it (the chain rule):

```math
\frac{\partial s_{100}}{\partial s_0} =
\frac{\partial s_{100}}{\partial s_{99}} \cdots
\frac{\partial s_2}{\partial s_1} \cdot
\frac{\partial s_1}{\partial s_0}
```

A falling pole makes a small change bigger at each step, so a long product explodes. Like a weather forecast, it is only useful for a short time ahead:

| Look ahead | Size of the gradient | Solved |
| --- | --- | --- |
| 10 steps (0.4 seconds) | 0.4 | No, too short to see where the push leads |
| 25 steps (1 second) | 1.7 | Yes |
| 50 steps (2 seconds) | 5.4 | No |
| 100 steps (4 seconds) | 66 | No |

"No" means that two runs still failed after 100,000 steps. Look ahead is `look_ahead` in `src/training/types/training_config.py`.

### Gradient (World Model)

It repeats three steps:

1. Practice in the simulator for 200 pushes
2. Train a network, the world model, to guess how the state changes: $s_{t+1} \approx s_t + f(s_t, \text{push}_t)$
3. Improve the policy inside the world model, with the same code as for the simulator

One simulator step is reused in many steps inside the world model, so it needs far fewer of them.

## Results

One step is one push in the simulator (0.04 seconds). A task counts as solved when at least 99% of 200 test runs end with the pole upright for the whole last second, 3 checks in a row.

| | Sampling (PPO) | Gradient (differentiable simulator) | Gradient (world model) |
| --- | --- | --- | --- |
| **Balance**, simulator steps | 14,400 | 17,200 | 600 |
| The same practice on a real cart | 10 minutes | 11 minutes | 24 seconds |
| Time to compute | 2 seconds | 4 seconds | 8 seconds |
| **Swing up**, simulator steps | 97,600 | 216,800 | 3,400 |
| The same practice on a real cart | 65 minutes | 2.4 hours | 2.3 minutes |
| Time to compute | 13 seconds | 56 seconds | 32 seconds |

In the swing-up, the pole starts hanging down. Each number is the median of 3 runs on a 4-core CPU, and all runs solved the task.

- **The world model needs 24 to 64 times fewer simulator steps**, but more computing per step. That pays off when steps are slow or expensive, like on a real robot. This cart is so cheap to simulate that sampling finishes first
- **The gradient through the simulator didn't win here.** There is only one push to choose, so sampling finds a good one quickly. The gradient should matter more for a humanoid, which moves dozens of joints at once: it says what to do with each joint. This example doesn't test that
- **A gradient only sees what is nearby.** To swing up, the pole first has to swing the wrong way. Sampling finds that by accident, while the gradient through the simulator needed the most steps
- **The world model is only right where it practiced.** After learning to balance, its guess for the next second is off by 0.3 degrees from a nearly upright start, and by about half a turn from a hanging start that it never saw. So it has to keep practicing in the simulator

### What Bigger Recipes Add

Here, the gradient methods forget everything after the 25 steps. SHAC, Dreamer and SuperMimic also use a critic, which guesses the score after that point. SuperMimic looks 32 steps ahead in its world model, and then asks the critic.

[FlashMimic](https://arxiv.org/abs/2612.45543) goes the other way: it uses no world model, but keeps old steps and learns from them again.

### Things to Try

- Change `look_ahead` to 10 or 50, and watch the gradient through the simulator fail
- Set `world_model_update_count` to 30, so that the world model is worse
- Add a critic to `improve_policy_by_gradient.py`, and see if the swing-up gets easier

### Where to Start Reading

1. `src/one_push.py`: the three ways with one number
2. `src/training/utils/improve_policy_by_gradient.py`: the gradient, used by both gradient methods
3. `src/training/utils/learn_by_world_model_gradient.py`
4. `src/training/utils/learn_by_sampling.py`
