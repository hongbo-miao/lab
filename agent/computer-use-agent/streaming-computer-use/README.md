# Streaming Computer Use

A small vision language model watches live video of a pretend screen, finds a blue square and clicks it. It can also fill in a form. It is written in Rust and shows what makes a computer use agent fast. It never touches the real screen or mouse.

The two sides run in one program and only talk over WebRTC, through a simulated network with a 40 ms round trip and a 20 Mbit/s upload:

```mermaid
flowchart LR
    subgraph Computer [Computer side]
        Board["Board<br/>pretend screen"] -->|"30 fps, and<br/>at every change"| Encoder[H.264 encoder]
        Board --> Reflex["Reflex<br/>what changed?"]
        Reflex -->|move x y| Mouse[Simulated mouse]
        Mouse -->|click| Board
    end

    subgraph Model [Model side]
        Decoder[H.264 decoder] --> Frame[Newest frame]
        Frame -->|"when the screen changes"| Change[Changed part]
        Change -->|"picture, 128 x 128"| Vision["Qwen3-VL-2B<br/>on PMetal and MLX"]
        Cache[(Instructions<br/>already read)] -.-> Vision
        Past[(Past answers)] -.->|guess| Vision
    end

    Encoder -->|"video, 1280 x 720"| Decoder
    Vision -->|"data channel:<br/>click x y"| Mouse
```

## Run

The model runs on the GPU of an Apple silicon Mac. The first run downloads the model and MLX, and takes a few minutes.

```bash
just dev
```

This opens a window that shows the mouse turning around when the square moves, with a red dot where it clicks. It keeps the real speed and only pauses for a second after each click.

## Evaluate

```bash
just evaluate
just evaluate form
just evaluate move-early
just test
```

Each task tests something else that a computer use agent has to be good at:

| Task | Tests | Counts as right |
| --- | --- | --- |
| `square` | Reacting fast when the screen changes | The click is on the square |
| `form` | Doing many steps in a row | Every field has the right text, and the form was sent once |

`just evaluate` runs every experiment and compares it with the first one of its task, in about eleven minutes. All experiments of a task get the same squares or forms, and take turns. With the name of a task or an experiment, it only runs that, and the first one to compare with. `just test` checks the rules around the model in a moment, without the model. These tests also run on Linux with `cargo test`, if the Liberation fonts are installed. It also checks the form checker: a perfect run has to pass, and wrong runs have to fail.

To try a new idea, add an option to `Options` or `FormOptions` in `src/evaluation.rs`, use it where the idea belongs, and add a line to `SQUARE_EXPERIMENTS` or `FORM_EXPERIMENTS`.

## How each approach works

| Approach | In plain words |
| --- | --- |
| **Live video** | Keep a video call open instead of asking for a photo every time. The newest picture is already there. |
| **No fixed pause** | Look as soon as the screen changes. Some agents wait after every action, such as 2 s by default in OSWorld. |
| **Watch while moving** | Keep the eyes open while the hand moves. When the screen changes, the mouse stops and turns around, instead of first clicking on the old place. |
| **Move early** | When someone says "upstairs, in the closet", start climbing the stairs at "upstairs". The model writes `450, 330, 512, 441`, and the first two numbers already are a corner of the box. The mouse starts moving there, and turns to the middle when the other two arrive. |
| **Move at once** | When something moves in the corner of your eye, reach for it while you work out what it is. The program compares the last two pictures, and the mouse starts moving to what is new. Only the model decides where to click. |
| **Reflex** | Pull your hand back before your brain knows why. The computer side sees its own screen without any delay, so it starts the mouse itself as soon as something changes. The click still waits for the model, and the model's place wins. |
| **Film every change** | Take a picture when something happens, instead of waiting for the next tick of the clock. |
| **Wake up on time** | A sleeping program on a Mac wakes up a few percent too late. This one sleeps a little shorter and stays awake for the last 2 ms. |
| **Look at the change** | Do not read the whole page again when one word changed. The model only sees the part of the screen around the change: 16 picture tokens instead of 220. |
| **Guess and check** | Checking an answer is faster than writing one. The program guesses the answer, and the model reads the guess at once and keeps what it would have written itself. For the square, the guess is the middle of the change, or its past answer for the same place in the picture. For the form, it comes from the task and the button list. This is also called speculative decoding. |
| **Skip certain text** | Do not wait for words that can only be one thing. Positions end at 1000, so after `450` only a comma and a space can follow. The program fills them in, and the model reads them together with the last digit instead of writing them one by one. |
| **Several actions** | Look at the form once and write down everything to do, instead of looking again after every field. Each action is sent as soon as it is written, so the mouse already moves while the model writes the next one. |
| **Button list** | Tell the model what is on the screen, such as `3. Email`. It answers with the number 3 instead of working out a place in the picture. Real systems can read such a list from the accessibility tree that screen readers use. |
| **Packed model** | Keep the 4-bit model packed while it runs. PMetal unpacks it by default, and the GPU then has to move more data for every token. |
| **Reused prompt** | Read the instructions once and remember them, so that only the new picture is read. |
| **Merged GPU steps** | Give the GPU one long list of work for the picture, instead of many small notes. |
| **Short answer** | Start the answer for the model, so that it only adds the numbers. For the part around a change, it only writes the two numbers of a click. |
| **Familiar question** | On the whole screen, ask for the box in the words that Qwen was trained with, and after the picture. |
| **Half-size picture** | A smaller picture has less to look at: 640 x 352 instead of 1280 x 704 gives 220 picture tokens instead of 880. |

## Results

Measured on an Apple M5 Pro.

### Clicking a moving square

The square jumps to another place while the simulated mouse is on its way, about 0.1 s into a 0.4 s move. Median of 20 steps:

| Experiment | Square moves to click | Compared | Model's click arrives after | Clicks on the old place | Hits |
| --- | --- | --- | --- | --- | --- |
| `watch` | 627 ms | | 224 ms | 0 | 20/20 |
| `wait` | 908 ms | +281 ms | 504 ms | 20 | 20/20 |
| `skip-certain-text` | 600 ms | -27 ms | 199 ms | 0 | 20/20 |
| `move-early` | 585 ms | -42 ms | 228 ms | 0 | 20/20 |
| `move-at-once` | 467 ms | -160 ms | 239 ms | 0 | 20/20 |
| `reflex` | 401 ms | -226 ms | 281 ms | 0 | 20/20 |
| `look-at-change` | 523 ms | -104 ms | 119 ms | 0 | 20/20 |
| `guess-answer` | 480 ms | -148 ms | 77 ms | 0 | 20/20 |
| `everything` | 401 ms | -226 ms | 78 ms | 0 | 20/20 |

- `wait` only looks again after the click. All the others watch while the mouse moves, and `everything` is what the window uses.
- `guess-answer` also looks at the change. `everything` combines watching, the reflex, looking at the change and guessing.
- The reflex, moving at once and moving early do not make the model faster. The mouse starts before the model is finished, and turns to the place that the model chose. When the model needs longer than the mouse, the click waits for it.
- **The reflex works so well because this screen is simple.** Only the square ever changes, so comparing two pictures almost finds it by itself. When several things change at once, there is no reflex, and the model looks at the whole screen again.
- Of the 401 ms, 400 ms is the chosen travel time of the mouse. The model's click arrives after 78 ms, while the mouse is still moving. With a mouse that jumps, the click would take about that long.
- A change on the screen reaches the model side in about 28 ms, median of 40. It was about 41 ms before every change was filmed at once.
- Without a reflex, the model side sends `stop` as soon as the screen changes. Otherwise the mouse can still reach the old place while the model is thinking.
- Both sides run on one computer, and the model still looks at one frame at a time.

### Filling in a form

Four fields and a button. The fields, their order and the texts change from form to form. Median of 20 forms:

| Experiment | Correct forms | Time per form | Compared | Looks |
| --- | --- | --- | --- | --- |
| `one-action` | 20/20 | 3709 ms | | 5 |
| `control-list` | 17/20 | 3216 ms | -493 ms | 5 |
| `several-actions` | 13/20 | 2309 ms | -1399 ms | 1 |
| `several-actions-with-list` | 20/20 | 2223 ms | -1486 ms | 1 |
| `guess-steps` | 20/20 | 2158 ms | -1551 ms | 1 |
| `every-form-trick` | 20/20 | 2041 ms | -1667 ms | 1 |

- Writing several actions at once saves the most time, because the model looks once instead of five times. On its own it is not reliable: this small model sometimes types the right text into the wrong field.
- With the button list, it is as reliable as one action at a time. The steps are sorted like the list, because with two different orders the model sometimes counts up instead of using the numbers.
- `guess-steps` checks all the steps at once instead of writing them. `every-form-trick` also starts the mouse at once.
- Of each time, 2000 ms is the chosen travel time of the mouse, 400 ms for each of the five actions. Without it, the time goes from 1709 ms to 41 ms. The simulated round trip alone is 40 ms: 20 ms for the first command and 20 ms for the last `done`.
- The program keeps track of which steps are done. The agent does not check on the screen whether the text arrived in the right field.
- The button list comes straight from the pretend screen, so the time to read a real one is left out.

### Before and after

The version before these tricks and the new one took turns on squares and forms that were not used while building it:

| Version | Square moves to click | Without the mouse travel | Hits | Time per form | Without the mouse travel | Correct forms |
| --- | --- | --- | --- | --- | --- | --- |
| Before | 473 ms | 73 ms | 100/100 | 2075 ms | 75 ms | 60/60 |
| Now | 402 ms | 2 ms | 100/100 | 2041 ms | 41 ms | 60/60 |

They also took turns with the model alone, on 144 squares in the cells of the grid, and on 144 squares anywhere. Most cells look the same to the model, because it only sees the part around the square. Anywhere, no two pictures are the same, so that is the fairer test:

| Version | Square | Total | Hits | Distance from the middle, median | 90% are closer than |
| --- | --- | --- | --- | --- | --- |
| Before | In a cell | 42 ms | 144/144 | 0.8 px | 8.1 px |
| Now | In a cell | 19 ms | 144/144 | 0.6 px | 13.4 px |
| Before | Anywhere | 91 ms | 122/144 | 23.2 px | 46.5 px |
| Now | Anywhere | 28 ms | 144/144 | 12.3 px | 17.1 px |

Where the time of the version before went:

| Click, without the mouse travel | Time | What helps |
| --- | --- | --- |
| Wait for the next video frame | 16 ms | Film every change |
| Encode, send, decode and compare | 31 ms | Reflex |
| Send the command back | 22 ms | Reflex |
| Mouse arrives late | 6 ms | Wake up on time |

In a form, waking up late cost 7.5 ms for each of the five actions. Now each action starts when the one before should have ended, so the delays do not add up.

### The model alone

Median of all 144 square positions. The instructions are only read once:

| Version | Model writes | Look at picture | Read prompt | Write answer | Total | Hits |
| --- | --- | --- | --- | --- | --- | --- |
| Rust and MLX, used now | Click near the change, guessed first | 6 ms | 14 ms | 0 ms | 19 ms | 144/144 |
| Rust and MLX, used before | Box around the change, guessed first | 10 ms | 21 ms | 10 ms | 42 ms | 144/144 |
| Rust and MLX, with the whole screen | Box | 32 ms | 38 ms | 95 ms | 165 ms | 144/144 |
| Rust and MLX, used before | Box, without the certain text | 32 ms | 37 ms | 67 ms | 136 ms | 143/144 |
| Rust and MLX, used before | Box | 32 ms | 37 ms | 94 ms | 163 ms | 143/144 |
| Rust and MLX, used before | Point | 32 ms | 37 ms | 44 ms | 113 ms | 137/144 |
| Python and MLX, used before | Point | 42 ms | 36 ms | 48 ms | 127 ms | 140/144 |
| Rust and llama.cpp, used before | Point | 60 ms | 64 ms | 53 ms | 176 ms | 141/144 |

- On the whole screen, a point lands about 14 pixels too far left, so some clicks miss. There the model writes the box around the square, and the click goes to the middle. In the small part around a change, the same mistake is small, so a click with two numbers is enough.
- The GPU needs about 95% of the time. It takes about 0.12 ms for every token it reads, and gets a few milliseconds faster below 64 tokens or 64 pieces of picture. That is why the small picture and the short question help so much.
- A guess that knows where the change is in the picture is right much more often. The model then reads once instead of about twice.
- Skipping certain text and checking a guess change some of the numbers a little, because the GPU rounds differently when it reads several tokens at once.
- After a pause of half a second, the GPU slows down and the model needs 31 ms instead of 19. Giving it tiny jobs while it waits did not help.
- These ideas were tried and left out: accepting a digit that is almost right missed up to 31 of 144 squares, merging the picture and the text into one GPU step saved 0.5 ms, and other MLX buffer sizes saved nothing.
- Smaller pictures of the whole screen are faster, but the model then misses many squares: 74/144 hits with 512 x 288.
- The engine matters more than the language. On MLX, Rust reads and writes about as fast as Python.
- The [PMetal](https://github.com/Epistates/pmetal) library runs the many small GPU steps for the picture one by one, which takes 61 ms. This project merges them with PMetal's `CompiledFn`, which takes 32 ms.
- PMetal builds MLX with Xcode. The `justfile` avoids that by using the official ready-built `mlx-metal` package.

### The tricks inside the model

Each version adds one trick to the version above it. Median of 21 square positions:

| Version | Look at picture | Read prompt | Write answer | Total | Speedup |
| --- | --- | --- | --- | --- | --- |
| No tricks | 290 ms | 204 ms | 400 ms | 894 ms | 1.0x |
| + Packed model | 288 ms | 201 ms | 157 ms | 646 ms | 1.4x |
| + Reused prompt | 289 ms | 124 ms | 158 ms | 571 ms | 1.6x |
| + Merged GPU steps | 148 ms | 122 ms | 157 ms | 427 ms | 2.1x |
| + Short answer | 148 ms | 122 ms | 102 ms | 373 ms | 2.4x |
| + Half-size picture | 32 ms | 37 ms | 94 ms | 164 ms | 5.5x |

All versions hit 21/21. The switches for this test are not part of this project. Skipping certain text, looking at the change and guessing came later, and take the model from 163 ms to 19 ms.

## Earlier experiment: send the screen over a network

This was measured with an earlier Python version, which has been removed. The PNG version asks for each screenshot. The WebRTC version sends H.264 video all the time. Both go through a simulated network with a 40 ms round trip and a 20 Mbit/s upload. Median of 40 changes:

| Screen | Sent as | Change to picture | Sent per change | Hits |
| --- | --- | --- | --- | --- |
| Plain | PNG request | 63 ms | 5 KB | 37/40 |
| Plain | WebRTC | 41 ms | 3 KB | 37/40 |
| Detailed | PNG request | 401 ms | 739 KB | 30/40 |
| Detailed | WebRTC | 46 ms | 14 KB | 21/40 |

- WebRTC saves the request, and the video sends little more than what changed.
- Video compression blurs a detailed picture, which may be why it has fewer hits.
- The network values are chosen, and packet loss is left out.
