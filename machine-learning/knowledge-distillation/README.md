# Knowledge Distillation

## Core Idea

A big network (the teacher) trains a small one (the student). The student doesn't only learn the right answer. It learns how sure the teacher is about every answer.

A label says that this image is a 5. The teacher says more: "this is a 5, but it looks a bit like a 3, and nothing like a 0". Those small probabilities hold what the teacher knows about how digits relate to each other.

```mermaid
flowchart LR
    A[Image] --> B[Teacher<br>big, already trained]
    A --> C[Student<br>small, learning]
    B --> D[5: 66%<br>3: 24%<br>8: 4%<br>...]
    C --> E[Student's guess]
    D --> F[Loss<br>How different are they?]
    E --> F
    F -->|update| C
```

The example uses handwritten digits (MNIST), and follows the paper that made the idea popular, [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531). It runs on macOS and Linux, and a GPU is optional.

```sh
just dev
```

## Results

The teacher makes 66 mistakes on the 10,000 test images. The student needs about a tenth of the multiplications. It is trained twice, once on all digits and once on images without a single 3:

| Student learns from | Mistakes, all digits | Mistakes, never saw a 3 | 3s recognized, never saw a 3 |
| --- | --- | --- | --- |
| Labels | 152 | 1,132 | 0% |
| Teacher, temperature 1 | 143 | 671 | 46% |
| Teacher, temperature 4 | 117 | 307 | 79% |
| Teacher, temperature 20 | 113 | 254 | 84% |

The last column is the surprising part. The student recognizes most 3s without ever seeing one, because the teacher kept saying things like "this 5 looks a bit like a 3".

In the first column, part of the gain comes from how the teacher was trained: on slightly shifted images, which the student never sees. Distillation passes on what the teacher learned from them.

Each number is the average of three students from one teacher. The run took 8 minutes on 4 CPU cores without a GPU.

## How It Works

### Temperature

A good teacher is almost always sure, so its probabilities look like a label: 98.4% for the 5, 1.6% for the 3, and nearly 0% for everything else. The knowledge is there, but too small to learn from.

Dividing the logits (the raw scores $z$) by a temperature $T$ before the softmax makes the small probabilities visible:

```math
p_i = \frac{e^{z_i / T}}{\sum_j e^{z_j / T}}
```

This is what the teacher sees in the first training image, a 5:

| Temperature | 5 | 3 | 9 | 8 | 0 |
| --- | --- | --- | --- | --- | --- |
| 1 | 98.37% | 1.63% | 0.00% | 0.00% | 0.00% |
| 4 | 66.30% | 23.78% | 4.10% | 4.09% | 0.04% |
| 20 | 20.43% | 16.64% | 11.71% | 11.70% | 4.73% |

### Loss

The student uses the same temperature while it learns. The loss is the KL divergence, which is 0 when the teacher's probabilities $p$ and the student's probabilities $q$ are the same:

```math
\text{loss} = T^2 \sum_i p_i \log \frac{p_i}{q_i}
```

A high temperature makes the gradients about $T^2$ times smaller, so the loss is multiplied by $T^2$ to make up for it. After training, the student is used at temperature 1.

Many projects add the normal loss on the labels too. It is left out here, so everything the student knows comes from the teacher.

### From Digits to Language Models

A language model also picks from a list of options, the next token, so the same loss works for each token. The main choice is what text the student learns from:

| Method | Text written by | Student learns from | Example |
| --- | --- | --- | --- |
| Learn from answers | Teacher | The text only, like normal fine-tuning | [DeepSeek-R1 distilled models](https://huggingface.co/deepseek-ai/DeepSeek-R1) |
| Learn from probabilities | Teacher or a dataset | The teacher's probabilities for each token | This example, for one token |
| On-policy distillation | Student | The teacher's probabilities for what the student wrote | [GKD](https://arxiv.org/abs/2306.13649) |

- Learning from answers only needs the teacher's text, so it works across different tokenizers
- Learning from probabilities carries more knowledge per token, but needs the teacher's logits, and usually the same tokenizer
- On-policy distillation corrects the mistakes that the student really makes, but the teacher has to run during training

### Things to Try

- Make the student smaller in `student_network.py`. In the paper, very small students needed a lower temperature
- Hide two digits instead of one
- Raise the student's score for 3 by a fixed amount after training. The paper did this, and reached 98.6% on the hidden digit

### Where to Start Reading

1. `src/distillation/utils/calculate_distillation_loss.py`: the whole idea in a few lines
2. `src/main.py`: the experiment
3. `src/distillation/utils/train_network.py`
