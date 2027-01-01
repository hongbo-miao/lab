# REINFORCE Leave-One-Out (RLOO) - Low-Rank Adaptation (LoRA)

Teaches a small language model to write better one or two sentence summaries of Reddit posts. Nobody writes the right answer down. A reward model scores each summary, and RLOO pushes the model toward the summaries that score higher.

| Part         | Used here                                                                                                                            |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| Policy model | [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) with a LoRA adapter, the only part that is trained                              |
| Reward model | [Skywork-Reward-V2-Qwen3-0.6B](https://huggingface.co/Skywork/Skywork-Reward-V2-Qwen3-0.6B), trained on human preferences and frozen |
| Posts        | [trl-lib/tldr](https://huggingface.co/datasets/trl-lib/tldr), posts up to 1,000 characters                                           |

## Run

```shell
just dev
```

## Results

50 steps, tested on 64 posts that were not used in training:

| Scored by                                                    | Before | After | Better on      |
| ------------------------------------------------------------ | ------ | ----- | -------------- |
| The reward model used in training (0.6B)                     | 1.63   | 3.14  | 52 of 64 posts |
| A larger one of the same family, not used in training (1.7B) | 2.12   | 4.10  | 52 of 64 posts |

For a post by someone about to work as an au pair:

- **Before**: "A parent shares a story about dealing with kids who refuse to give them things they're not supposed to have, like a remote control, and questions if there's a better way to handle it."
- **After**: "A Reddit user shares that they're preparing to become an au pair and struggle with handling children who refuse to give them things they're not supposed to have, leading to a harsh approach that resulted in a tantrum, prompting them to consider alternative methods for managing conflicts."

The trained model packs in more detail, and its summaries are about 20% longer. That is what this reward model likes: on average, it scores the short summaries written by the Reddit users lowest. RLOO learns the taste of the reward model, good or bad.

## Core Idea

A score alone says little. Is 2 good? It depends on the post. So RLOO writes several summaries of the same post and asks of each one: **did it beat the others?**

With four summaries of one post:

| Summary | Reward | Average of the other three | Advantage | Effect           |
| ------- | ------ | -------------------------- | --------- | ---------------- |
| A       | 3      | (1 + 2 + 2) / 3 = 1.67     | +1.33     | Made more likely |
| B       | 1      | (3 + 2 + 2) / 3 = 2.33     | -1.33     | Made less likely |
| C       | 2      | (3 + 1 + 2) / 3 = 2        | 0         | No push          |
| D       | 2      | (3 + 1 + 2) / 3 = 2        | 0         | No push          |

"Leave one out" means that a summary's own reward stays out of its baseline. If it were included, each summary would be compared partly with itself, which shrinks every advantage.

## Key Math

**1. Reward with a penalty for drifting.** $r_i$ is the reward model's score for summary $y_i$ of post $x$:

```math
R_i = r_i - \beta \log \frac{\pi_\theta(y_i|x)}{\pi_\text{ref}(y_i|x)}
```

$\pi_\theta$ is the model being trained and $\pi_\text{ref}$ is the original model. If training makes a summary much more likely than the original model would, it loses some reward. This makes it harder to win with strange text that only the reward model likes. With LoRA, the original model is the same model with the adapter turned off, so it takes no extra memory.

**2. Advantage.** The reward minus the average reward of the other $G - 1$ summaries:

```math
A_i = R_i - \frac{1}{G-1} \sum_{j \neq i} R_j
```

**3. Update.** Move the weights to make each summary more likely, in proportion to its advantage. A negative advantage makes it less likely:

```math
\nabla_\theta J = \frac{1}{G} \sum_{i=1}^{G} A_i \, \nabla_\theta \log \pi_\theta(y_i|x)
```

This is REINFORCE, the oldest policy gradient method, with a better baseline.

## Compared with PPO and GRPO

|                        | PPO                                 | GRPO                                      | RLOO                       |
| ---------------------- | ----------------------------------- | ----------------------------------------- | -------------------------- |
| Compares a reward with | The guess of a second trained model | The group average                         | The average of the others  |
| Then                   | Spreads it over the tokens (GAE)    | Divides by the group's standard deviation | Nothing                    |
| Good for               | Learning a value for every token    | Right or wrong rewards, such as math      | Scores from a reward model |

The division is the main difference from GRPO. When four summaries score 0.51, 0.50, 0.50 and 0.50, RLOO barely updates, because the difference is tiny. GRPO scales it up to a full-size update, even if it is only noise.
