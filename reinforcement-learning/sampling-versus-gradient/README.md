# Sampling versus Gradient

## Core Idea

A robot can learn a movement in three ways. Here, all three learn to balance a pole on a cart, by pushing the cart left or right 25 times per second:

| | Trying (sampling) | Real physics (gradient) | Imagination (world model) |
| --- | --- | --- | --- |
| Idea | Try random pushes, and do more of what went well | Calculate how each push should change | Learn to imagine the physics, then calculate through that |
| Needs to know the physics | No | Yes | No |
| Example | PPO | [SHAC](https://arxiv.org/abs/2204.07137) | [Dreamer](https://arxiv.org/abs/2301.04104), [SuperMimic](https://arxiv.org/abs/2610.28480) |

It runs on a CPU, on macOS and Linux.

```sh
just push
just dev
```

- `just push`: the whole idea with a single number, in a second. Start here
- `just dev`: the cart and pole, in about 9 minutes. It saves `three-ways.gif` and `learning-curve.png` in `output`

## The Key Math, With One Push

Push a box so that it stops at 6 m. In the real world, it slides 2 m for each unit of push. The cost is how far off it is, squared:

```math
\text{cost} = (2 \cdot \text{push} - 6)^2
```

The first push is 0, so the box stays at 0 m and the cost is 36. How should the push change?

- **Trying**: try 8 random pushes and keep the best one. It works without knowing anything, but most tries are wasted
- **Real physics**: the slope of the cost says which way to go, and how strongly:

  ```math
  \frac{d \, \text{cost}}{d \, \text{push}} = 2 \cdot (\text{distance} - 6) \cdot 2 = 2 \cdot (0 - 6) \cdot 2 = -24
  ```

  Move against the slope in a small step: $0 - 0.1 \cdot (-24) = 2.4$. The box now slides to 4.8 m, after one try
- **Imagination**: nobody tells it the 2. It pushes twice, measures, and guesses 1.8. The slope becomes $-21.6$, a bit wrong but in the right direction

This is what `just push` prints:

| Distance after each step | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Trying, 8 tries per step | 1.32 | 2.17 | 5.36 | 6.02 | 6.02 |
| Real physics | 4.80 | 5.76 | 5.95 | 5.99 | 6.00 |
| Imagination | 4.32 | 5.53 | 5.87 | 5.96 | 5.99 |

An imagined slope doesn't have to be perfect. It has to point the right way.

## From One Push to a Pole

Now a small network (the policy) chooses every push, and each push changes everything that comes after it.

```mermaid
flowchart LR
    S[Cart and pole] --> P[Policy<br>chooses a push]
    P --> T[Trying<br>real cart, random pushes]
    P --> R[Real physics<br>real equations]
    P --> W[Imagination<br>learned network]
    T -- "was it better than expected?" --> U[Improve the policy]
    R -- slope --> U
    W -- slope --> U
```

### Trying

A second network, the critic, guesses the score. If it expected 10 and the try got 12, the advantage is $+2$, and the pushes of that try become more likely. This is PPO, explained in [Super Mario Bros](../super-mario-bros).

### Real Physics

The slope passes backward through every step, and each step multiplies it (the chain rule):

```math
\frac{\partial s_{100}}{\partial s_0} =
\frac{\partial s_{100}}{\partial s_{99}} \cdots
\frac{\partial s_2}{\partial s_1} \cdot
\frac{\partial s_1}{\partial s_0}
```

A falling pole makes a small change bigger at each step, so a long product explodes. Like a weather forecast, it is only useful for a short time ahead:

| Look ahead | Size of the slope | Solved |
| --- | --- | --- |
| 10 steps (0.4 seconds) | 0.4 | No, too short to see where the push leads |
| 25 steps (1 second) | 1.7 | Yes |
| 50 steps (2 seconds) | 5.4 | No |
| 100 steps (4 seconds) | 66 | No |

"No" means that two runs still failed after 100,000 tries. Look ahead is `look_ahead` in `src/training/types/training_config.py`.

### Imagination

It repeats three steps:

1. Practice with the real cart for 200 pushes
2. Train a network, the world model, to guess how the state changes: $s_{t+1} \approx s_t + f(s_t, \text{push}_t)$
3. Improve the policy inside the world model, with the same code as for the real physics

One real push is reused in many imagined ones, so it needs far fewer real pushes.

## Results

One try is one push of the real cart (0.04 seconds). A task counts as solved when at least 99% of 200 test runs end with the pole upright for the whole last second, 3 checks in a row.

| | Trying | Real physics | Imagination |
| --- | --- | --- | --- |
| **Balance**, real tries | 14,400 | 17,200 | 600 |
| Practice time on a real cart | 10 minutes | 11 minutes | 24 seconds |
| Time to compute | 2 seconds | 4 seconds | 8 seconds |
| **Swing up**, real tries | 97,600 | 216,800 | 3,400 |
| Practice time on a real cart | 65 minutes | 2.4 hours | 2.3 minutes |
| Time to compute | 13 seconds | 56 seconds | 32 seconds |

In the swing-up, the pole starts hanging down. Each number is the median of 3 runs on a 4-core CPU, and all runs solved the task.

- **Imagination needs 24 to 64 times fewer real tries**, but more computing per try. That pays off when real tries are slow or expensive. This cart is so cheap to simulate that plain trying finishes first
- **The real slope didn't win here.** There is only one push to choose, so random tries find a good one quickly. The slope should matter more for a humanoid, which moves dozens of joints at once: it says what to do with each joint. This example doesn't test that
- **A slope only sees what is nearby.** To swing up, the pole first has to swing the wrong way. Trying finds that by accident, while the slope through the real physics needed the most tries
- **Imagination is only right where it practiced.** After learning to balance, its guess for the next second is off by 0.3 degrees from a nearly upright start, and by about half a turn from a hanging start that it never saw. So it has to keep practicing for real

### What Bigger Recipes Add

Here, the gradient methods forget everything after the 25 steps. SHAC, Dreamer and SuperMimic also use a critic, which guesses the score after that point. SuperMimic looks 32 steps ahead in its imagination, and then asks the critic.

[FlashMimic](https://arxiv.org/abs/2612.45543) goes the other way: it uses no imagination, but keeps old tries and learns from them again.

### Things to Try

- Change `look_ahead` to 10 or 50, and watch learning from the real physics fail
- Set `world_model_update_count` to 30, so that the imagination is worse
- Add a critic to `improve_policy_by_gradient.py`, and see if the swing-up gets easier

### Where to Start Reading

1. `src/one_push.py`: the three ways with one number
2. `src/training/utils/improve_policy_by_gradient.py`: the slope, used by both gradient methods
3. `src/training/utils/learn_from_imagination.py`
4. `src/training/utils/learn_by_trying.py`
