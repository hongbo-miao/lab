# NVIDIA Dex

[Dex](https://github.com/NVlabs/Dex) trains robot hands and grippers in simulation. This example trains a robot arm to lift a cube, and tests a robot hand that NVIDIA has already trained to insert parts.

There is no training code here. The [justfile](justfile) installs Dex and runs its own recipes. Dex's play script can't record videos, so [record_play.py](src/record_play.py) adds that.

## When to Use It

[Isaac Lab](https://isaac-sim.github.io/IsaacLab) is the general framework for robot learning. Dex runs on top of it and adds a path for finger contact:

```mermaid
flowchart LR
    A[Teacher<br>knows the exact object position] -->|copy| B[Student<br>sees only cameras or touch]
    B --> C[Deployment<br>same task, rebuilt from the training run]
```

| Job | Use |
| --- | --- |
| Grasp many different objects with a hand | Dex |
| Insert a plug or a test tube | Dex |
| Push, reach, or lift with a simple gripper | Isaac Lab |
| Walking robots | Isaac Lab |
| Commercial products | Isaac Lab, because the [Dex license](https://github.com/NVlabs/Dex/blob/main/LICENSE) only allows research and evaluation |

## Run It

You need x86 Linux, an NVIDIA GPU, [uv](https://docs.astral.sh/uv) and [just](https://just.systems).

```sh
just install
```

Isaac Sim only starts after you accept the [NVIDIA Omniverse license](https://docs.isaacsim.omniverse.nvidia.com/latest/common/NVIDIA_Omniverse_License_Agreement.html). If you agree with it:

```sh
export OMNI_KIT_ACCEPT_EULA=YES
```

Then check the installation, train for two hours, test the result, and record a video in `output`:

```sh
just check
just train-lift
just test-lift
just record-lift
```

NVIDIA's trained hand needs a Hugging Face account with access to [nvidia/ADEPT](https://huggingface.co/nvidia/ADEPT):

```sh
uvx hf auth login
just download-insertion
just test-insertion
just record-insertion
```

For comparison, Isaac Lab has its own lift:

```sh
just train-isaac-lab-lift
just record-isaac-lab-lift
```

## Results

On one NVIDIA RTX PRO 6000:

| Policy | Training | Object at the goal | GPU memory |
| --- | --- | --- | --- |
| Dex, arm lifts a cube | 2 hours | 91% over 1,025 episodes | 11.8 GB |
| NVIDIA's trained hand, inserts a part | None, already trained | 51% over 512 episodes | 6.8 GB |
| Isaac Lab, arm lifts an object | 45 minutes, still improving | 75% at the end of training | 4.5 GB |

This is not a ranking. The two lifts use different physics and success rules. The Dex numbers are the share of robots with the object at the goal whenever an episode ends, not the success rate of each attempt.

## Videos

**Dex, arm lifts a cube.** Trained here for two hours. The arm picks up the cube and holds it 0.5 m above the table.

<https://github.com/user-attachments/assets/b163e52b-325e-42c6-940c-7cc1e6889313>

**NVIDIA's trained hand, inserts a part.** Trained by NVIDIA, only tested here. The four-finger hand picks up the white part and puts it into the matching hole of the blue board.

<https://github.com/user-attachments/assets/ae99dccf-1b11-4e57-aa04-9185feb7ea61>

**Isaac Lab, arm lifts an object.** Trained here for 45 minutes, for comparison. The arm carries a small object to the red dot, which moves each time. The table turns green when the object gets there.

<https://github.com/user-attachments/assets/76f05d39-1e8a-4c21-9a50-b053e3c933fb>

## What to Notice

**The task gets harder by itself.** When the robots do well, Dex raises the difficulty with heavier randomization, from 0 up to 50. So the score can fall while the robot gets better:

| Training time | Difficulty | Object at the goal |
| --- | --- | --- |
| 15 minutes | 13 | 37% |
| 30 minutes | 30 | 86% |
| 45 minutes | 47 | 78% |
| 60 minutes | 50 | 74% |
| 118 minutes | 50 | 69% |

These numbers are lower than the 91% in the test, because training counts every moment, also while the arm is still reaching, and adds random movements to explore.

**Two hours is short.** They cover 2,085 of the 30,000 updates in NVIDIA's recipe.

**The policy can't leave the simulator yet.** The trained arm is a teacher: it reads the cube's position from the simulator. A real robot needs a student that learns from cameras, which is the next step in the [Dex tutorial](https://github.com/NVlabs/Dex/blob/main/docs/manual/tutorial-chain.md).
