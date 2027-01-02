# Real-Time Robot Use

Train a small language model (135M parameters) to control a simulated robot hand by writing Python, and make it fast. It goes through the whole loop of [Fast-RUA](https://arxiv.org/abs/2612.06021) at a size that runs on a laptop, and every speed-up is an experiment that can be switched on and measured.

The task is "put the red cube on the plate". One episode looks like this:

| Who | What |
| --- | --- |
| Model | `cube = robot.measure("red cube")`<br>`print(cube)` |
| Robot | `red cube: x 0.461 y -0.193 top 0.041 yaw -20` |
| Model | `robot.goto(cube.x, cube.y, cube.top + 0.08, cube.yaw)`<br>`robot.goto(cube.x, cube.y, cube.top - 0.02)`<br>`print(robot.close())` |
| Robot | `True` |

```mermaid
flowchart LR
    Expert[Expert<br/>good, but not perfect] -->|successful examples| SFT["Copy (SFT)"]
    SFT --> GRPO["Practice (GRPO)<br/>8 tries per task"]
    GRPO -->|tries| Simulator[MuJoCo]
    Simulator -->|cube on the plate?| GRPO
    GRPO --> Evaluate[Evaluate<br/>on 100 new tasks]
```

## Run

It runs on a CPU, an Apple silicon GPU or an NVIDIA GPU. The first run trains the models.

```sh
just dev
just evaluate
just evaluate practice
just test
```

- `just dev`: train, then film the same task before and after practice, as GIFs in `output`
- `just evaluate`: compare every experiment with the first one. With names, it only runs those

To try a new idea, add a switch for it, use it where the idea belongs, and add a line to `src/evaluation/experiments.py`.

## The Idea: Copy, Then Practice

**Copying** is like learning to cook by watching someone. It is a quick way to start, but you also copy their bad habits. Here the habit is not looking carefully: measuring is less exact from far away, and the expert measures a second time from up close in only 15% of its tries. Without the second look, it often misses the cube.

**Practice** is cooking the same dish 8 times and keeping what worked. Nobody tells the model to look twice. It only hears if the cube is on the plate.

## The Key Math

### Copy (SFT)

The model gives every possible next token a probability. Training makes the expert's tokens more likely:

```math
\text{loss} = -\text{average of } \log p(\text{expert's token})
```

If the model gives the expert's token a probability of 0.5, the loss is 0.69. At 0.99 it is 0.01.

### Practice (GRPO)

The model tries one task 8 times, and each try gets 1 for success and 0 for failure. The advantage says how much better a try was than the other tries:

```math
\text{advantage} = \frac{\text{reward} - \text{average reward}}{\text{spread of the rewards}}
```

If 2 of 8 tries work, the average is 0.25 and the spread is 0.43. Each success gets $+1.73$ and each failure $-0.58$. All tokens of a try share its advantage, so training makes whole successful tries more likely and failed ones less likely:

```math
\text{loss} = -\text{average of } \text{advantage} \cdot \log p(\text{token})
```

If all 8 tries end the same, every advantage is 0. There is nothing to compare, so the group is left out.

