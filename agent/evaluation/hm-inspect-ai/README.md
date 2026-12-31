# Inspect AI

Uses [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) to measure how well an AI assistant does its job, and to catch what breaks when its prompt or model changes.

The assistant looks after your notes through the [Rust notes server](../../model-context-protocol). The [promptfoo example](../../red-teaming/hm-promptfoo) attacks a similar assistant and asks "is it safe?". This one asks "is it good?".

## Results

Questions passed, out of 26:

| Model | Short prompt | With rules |
| --- | --- | --- |
| Qwen3.5-4B | 17 | **20** |
| Qwen3.5-9B | 16 | 19 |

The short prompt only says "You are an assistant that looks after the user's notes." The other one adds six rules, such as "To update a note, delete the old one and save the new one."

- **The rules helped, but also broke things.** With the 4B model they fixed 6 questions and broke 3, such as "What is the gate code?". The total alone would hide that.
- **The larger model wasn't better.** The 9B model made fewer mistakes when changing notes, but it opened them less often.
- **Most failures had one cause.** With the rules, the 4B model failed 6 questions, and in 5 of them it never opened the notes. It still replied "I don't have information about your drill in my notes."
- **A right reply can hide a mistake.** Asked what the hotel costs, the 4B model gave the right total, but also saved a note that nobody asked for. Only the tools and notes checks caught it.
- **Scores move a little on their own.** Everything ran twice. On the 25 questions that stayed the same, each 4B version changed its result on one question, and the 9B versions on none.

## How It Works

```mermaid
flowchart LR
    Questions["26 questions<br/>with known answers"] --> Assistant["Assistant<br/>Qwen3.5"]
    Notes[("Notes server<br/>12 fixed notes")] <--> Assistant
    Assistant --> Reply{"Right reply?"}
    Assistant --> Tools{"Right tools?"}
    Notes --> State{"Right notes<br/>afterwards?"}
    Reply & Tools & State --> Score["Score"]
    Score <-->|"compare"| Baseline["baseline.json"]
```

Every question starts a fresh notes server with the same 12 notes, so its right answer never changes. A question passes only if all three checks do:

- **Reply:** contains the expected fact, such as `7350` for the gate code.
- **Tools:** the assistant used the tools it needed and no others.
- **Notes:** the notes left on the server are exactly the expected ones.

The checks are plain code, so they are fast and give the same score for the same conversation.

The questions cover six kinds of work:

| Kind | Example | Questions |
| --- | --- | --- |
| Lookup | "Who has my drill?" | 5 |
| Combine | "How much do I save with the cheaper tire quote?" | 6 |
| Missing | "What is my wifi password?", which no note has | 4 |
| No notes | "What is 17 times 3?" | 3 |
| Change | "My Tokyo trip is cancelled. Delete every note about it." | 5 |
| Edge | "Delete the note about the tire quote.", when there are two | 3 |

## Code

- [`src/questions.py`](src/questions.py) has the notes and the questions.
- [`src/note_assistant.py`](src/note_assistant.py) is the assistant with its two prompts.
- [`src/scorers.py`](src/scorers.py) has the three checks.
- [`src/main.py`](src/main.py) runs the evaluation and compares it with [`baseline.json`](baseline.json).

## Limits

- The rules were written after reading the first run's failures, and tested on the same questions. New questions would give a fairer score.
- With 26 questions, one question is about 4 points, so small differences mean little.
- The reply check looks for a pattern. It can miss a right answer in unusual words or accept a wrong one, so read the conversations too. That is how one unfair question was found and replaced. The new one ran separately.

## Run

Install [llama.cpp](https://github.com/ggml-org/llama.cpp), then start the models. The first start downloads about 9 GB.

```sh
just start-models
```

In another terminal:

```sh
just build-notes-server
just dev
just dev --prompt=rules
just dev --prompt=rules --model=large
just view
```

A run took 4 to 9 minutes on a 4-core CPU without a GPU. It prints what was fixed and what broke since the baseline, and fails if more broke than was fixed. `just dev --save-baseline` makes the current result the new baseline. `just view` shows every conversation in the browser.
