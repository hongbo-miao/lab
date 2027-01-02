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
just dev many-tasks notes
just test
```

- `just dev`: train, then film the same task before and after practice, as GIFs in `output`
- `just dev` with names: film those experiments instead. The ones with many tasks build a tower of three cubes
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

## How Each Approach Works

| Approach | In plain words |
| --- | --- |
| **Copy first** | Without copying, the untrained model never succeeds. All tries get the same score, so practice would have nothing to learn from. |
| **Short answers** | Write only the code, without explaining it first. Every word costs time. |
| **Notes in the code** | Write short comments about what the code doesn't say, such as which cube comes next. See [below](#notes-in-the-code). |
| **Measuring tool** | Ask the robot for a position in meters, instead of calculating it from a picture's columns and rows. Small models are bad at arithmetic. |
| **Several moves per answer** | Write a whole phase, such as "go there, go down, close", in one answer. Python variables like `cube` stay for the next answer. |
| **Remember the conversation** | Read only what is new, instead of everything again for each answer. This is also called a KV cache. |
| **Practice together** | 64 robots try at the same time, and the model answers all of them in one batch. |
| **Only mixed groups** | Skip a group when all its tries ended the same. Its advantages are 0, so this loses nothing. |
| **Guess and check** | Checking an answer is faster than writing one. A table of what the expert wrote after the same few tokens guesses up to 16 tokens, and the model checks them all at once. It keeps what it would have written itself. This is also called speculative decoding. |

## Results

Measured on an Apple M5 Pro with PyTorch. Every experiment gets the same 100 new tasks, and always takes the likeliest token. Time is the model's thinking time with one robot, without the robot's movement, as the median of 10 tasks:

| Experiment | Success | Measured twice | Answers | Tokens | Time per answer | Time per task |
| --- | --- | --- | --- | --- | --- | --- |
| `copy-expert` | 74% | 0% | 3.5 | 214 | 0.32 s | 0.91 s |
| `untrained` | 0% | 0% | 5.0 | 271 | 0.25 s | 1.85 s |
| `practice` | 100% | 100% | 3.0 | 164 | 0.32 s | 0.87 s |
| `one-move` | 74% | 0% | 10.1 | 181 | 0.10 s | 0.85 s |
| `long-thinking` | 71% | 0% | 3.6 | 629 | 0.97 s | 3.01 s |
| `own-math` | 5% | 0% | 4.9 | 535 | 0.42 s | 2.91 s |
| `forget-conversation` | 74% | 0% | 3.5 | 214 | 0.36 s | 1.06 s |
| `guess-and-check` | 74% | 0% | 3.5 | 214 | 0.06 s | 0.19 s |
| `everything` | 100% | 100% | 3.0 | 164 | 0.07 s | 0.18 s |

All experiments copied the expert, except `untrained`. Only `practice` and `everything` also practiced. The experiments with many tasks have [their own table](#notes-in-the-code). Differences of a few points are luck.

- **Practice teaches the second look.** Six training runs with different luck went from 71-74% to 96-100%. When the model picks tokens at random by their probability, as in practice, they reach 95-99%
- **Long thinking takes three times as long and doesn't help here.** The thinking was written for this example, about 130 tokens per answer. Real reasoning models can write thousands
- **The measuring tool matters most for success.** Without it, the model has to do arithmetic in words, and almost always misses the cube
- **One move per answer isn't slower for the model here**, because it writes about as many tokens. Every extra answer would cost more with a network in between
- **Remembering the conversation saves little**, because these conversations are only about 360 tokens long
- **Guess and check is about 5 times as fast, with the same success.** The code is very regular, so the model runs 8 times per answer instead of 61

### Notes in the Code

Code says how the hand moves, but not why. `cube` was the red cube a moment ago, and is the green one now. [PyRUA-Coder](https://arxiv.org/abs/2612.17172) adds only what the code leaves out, as short comments. Its authors found that this helps mostly on tasks that the model has never seen.

To try that, two models learn the same moves, and one of them also writes notes:

```python
# now: blue cube on plate
# later: green cube on blue cube, red cube on green cube
cube = robot.measure("blue cube")
place = robot.measure("plate")
```

Both practice four kinds of tasks with one to three steps, where A, B and C are cubes: "A on the plate", "A on B", "A on the plate, B on C" and "A on the plate, B on C, A on B". The towers in the test are new to both. Average of three training runs, with the lowest and the highest in brackets:

| Experiment | Practiced kinds | New: A on B, C on A | New: A on the plate, B on A | New: A on the plate, B on A, C on B |
| --- | --- | --- | --- | --- |
| `many-tasks-copied` | 55% (54-55) | 17% (17-18) | 55% (55-55) | 5% (5-6) |
| `notes-copied` | 46% (45-47) | 23% (21-25) | 35% (33-36) | 14% (14-14) |
| `many-tasks` | 77% (50-100) | 14% (0-29) | 61% (0-99) | 35% (0-79) |
| `notes` | 93% (78-100) | 81% (54-95) | 93% (80-99) | 90% (74-98) |

- **Notes keep the plan.** On 150 towers of three cubes, the practiced models with notes planned all three steps correctly every time. Without notes they did in 38. They often picked up a cube that was already in place
- **Notes don't steady the hand.** In the weakest run with notes, every plan was right, but cubes were released off-centre and fell off
- **Practice is a gamble with few runs.** Without notes, one run got worse with practice and another reached 100% on the practiced kinds. In that second run, the model without notes beat the one with notes on three of the four columns. Three runs are enough to see that the plans differ, but not for exact success rates
- **Notes cost little.** They add about 15% more tokens per answer, where long thinking writes about three times as many
- **The plan has to be as long as the longest task.** In a first trial without three-step tasks, the notes never listed a third step

### Where the Time Goes

One full run takes about 5 minutes: 15 seconds to copy, 3 minutes to practice, and the test. In practice, the robots' tries take about 8 seconds per update, and learning from them 2 seconds. Only mixed groups skipped about half of the groups.

With one robot, the GPU needs about 78% of an answer's time, and 90% with guess and check. The rest is Python and starting the GPU work, so a faster language alone would save at most 22% and 10%.

### What Is Simplified

- The model reads text and never sees a picture. `measure` gets the position from the simulator and adds an error that grows with distance
- Most experiments have one kind of task, and the test differs from practice only in where things are. The experiments with many tasks have seven kinds, all with the same cubes and plate
- The robot never tries again after a failed grasp, because the expert never shows that
- The hand floats, without an arm
- Fast-RUA uses a 27B vision language model for its practice stage, a separate trained model for guessing, and far more tasks

### What Comes Next

- Pictures, with a small vision language model
- A learned skill, like in [π1](https://www.pi.website/blog/pi1), as a tool that the code can call
- Notice a failed grasp, and try again

### Where to Start Reading

1. `src/training/expert.py`: what the model copies
2. `src/training/copy_expert.py`: SFT
3. `src/training/practice.py`: GRPO
4. `src/agent/play.py`: how the model answers, with and without guessing
5. `src/evaluation/experiments.py`: the list to add ideas to
