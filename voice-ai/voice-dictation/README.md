# Voice Dictation

Hold <kbd>Alt</kbd> <kbd>Shift</kbd> <kbd>Space</kbd> in any app and speak, or press it once to start and once more to finish. The text goes where the cursor is. Everything runs on the computer.

```mermaid
flowchart LR
    shortcut["Global shortcut"] --> dictation["Dictation thread<br/>Rust, Tauri"]
    microphone["Microphone"] --> dictation
    dictation --> speech["Cohere Transcribe<br/>transcribe.cpp"]
    dictation -- "long speech" --> detection["Silero VAD<br/>transcribe.cpp"]
    detection -- "pause" --> speech
    speech -- "live words while speaking" --> bar["Floating bar<br/>Svelte"]
    speech -- "text at a pause or on release" --> cleaner["Whispy Cleanup<br/>Candle"]
    cleaner -- "final text" --> paste["Clipboard and paste"]
    cleaner -- "final text" --> window["Main window<br/>Svelte"]
```

- On first use, press **Download models** in the main window. The models come from Hugging Face, and the shortcut works once they are ready.
- While you speak, Cohere Transcribe hears the recording again about twice a second. The bar shows the words that two runs agree on.
- Speech longer than 20 seconds is split at the longest pause, and the part before it is finished while you speak. So the wait on release stays short. Cohere Transcribe hears at most 35 seconds at once, so longer speech has to be split anyway.
- Whispy Cleanup removes filler words and applies spoken corrections: "Send the report to Anna, no, to David" becomes "Send the report to David".
- macOS asks for the microphone and Accessibility permissions. Without Accessibility, the text stays on the clipboard.

## How each approach works

| Approach                         | In plain words                                                                                                                                                                                                                                                                                                                                                                     |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **On this computer**             | Ask someone in the room instead of calling abroad. No sound is sent over the internet, so there is no network wait.                                                                                                                                                                                                                                                                |
| **Ready before you speak**       | Keep the kitchen open instead of unlocking it for every order. The models stay loaded, and the floating bar is only hidden.                                                                                                                                                                                                                                                        |
| **Warm-up**                      | Start the engine before the passenger gets in. The first run prepares the GPU, so the app cleans up "Hello." once while it starts.                                                                                                                                                                                                                                                 |
| **On the GPU**                   | Many cooks instead of a few. Both big models run on the GPU of the Mac through Metal.                                                                                                                                                                                                                                                                                              |
| **Packed models**                | Round the numbers in the speech model to 4 bits. There is less to move through memory for every word.                                                                                                                                                                                                                                                                              |
| **Small specialist**             | Ask a proofreader, not a professor. The clean-up model is small and was only trained to clean up dictated text.                                                                                                                                                                                                                                                                    |
| **Read the prompt once**         | Remember the house rules instead of reading them before every job. The instructions for the clean-up are always the same, so the model reads them once when the app starts.                                                                                                                                                                                                        |
| **Guess and check**              | Mark a copied page instead of writing it again. The cleaned text is mostly the spoken text, so the app guesses that the next 32 pieces stay the same, and the model checks them all at once. It keeps the pieces that are right, so guessing does not change the text.                                                                                                             |
| **Listen while you speak**       | Take notes during the talk, not after it. The app hears the recording again 400 ms after the last time, although Cohere Transcribe can only read finished recordings.                                                                                                                                                                                                              |
| **Show what two runs agree on**  | The newest word can still change, because the rest of it was not spoken yet. Waiting for a second opinion keeps the words from flickering.                                                                                                                                                                                                                                         |
| **One model for both**           | The live words and the final text come from the same model, so the text hardly changes on release.                                                                                                                                                                                                                                                                                 |
| **Finish at pauses**             | Wash the dishes while you cook. After 20 seconds, the part before the longest pause is transcribed and cleaned while you still speak, so only the rest is left on release.                                                                                                                                                                                                         |
| **Cut at the longest pause**     | Cut the cake between the slices. Silero VAD finds where nobody speaks, so that no word is cut in half.                                                                                                                                                                                                                                                                             |
| **Hold the last sentence**       | Do not seal the envelope yet. People pause before they correct themselves, so the last sentence of a part waits for the next one.                                                                                                                                                                                                                                                  |
| **Hear the last sentence twice** | Read the line above again before you go on. The model uses the words before to understand the next ones, so right after a split it can hear "today" instead of "to David". The next part starts at an earlier pause, and the model hears the last words again. The app drops the copy, so nothing appears twice. If it does not find the same words again, it splits without this. |
| **Check before finishing**       | Clean the part with and without its last sentence. If the start comes out differently, the last sentence corrects it, and both wait.                                                                                                                                                                                                                                               |
| **Paste, not type**              | Put down the whole page instead of writing it letter by letter.                                                                                                                                                                                                                                                                                                                    |

## Results

Measured on an Apple M5 Pro with our own recordings of the computer voices of macOS. Median of 5 runs, except where noted.

### From release to cleaned text

| Speech | Everything after release | Finish at pauses |
| ------ | ------------------------ | ---------------- |
| 4 s    | 110 ms                   | 184 ms           |
| 15 s   | 266 ms                   | 314 ms           |
| 30 s   | 457 ms                   | 369 ms           |
| 58 s   | 867 ms                   | 288 ms           |

- The text was the same with and without splitting.
- "Finish at pauses" is what the app does, so it also shows live words while the person speaks. Short speech is not split, and takes up to 0.1 s longer, partly because the last run for the live words has to end first.
- The "Finish at pauses" times for 30 s and 58 s are the median of 3 runs.
- While a part is finished, the live words stand still for about 0.6 s. "Hear the last sentence twice" adds 0.1 to 0.2 s to that. It also adds 0.1 s to the wait after 30 s of speech, and nothing after 58 s.

### Where the time goes

Everything after release, without live words:

| Speech | Transcribe | Clean up | Total  |
| ------ | ---------- | -------- | ------ |
| 4 s    | 90 ms      | 20 ms    | 110 ms |
| 15 s   | 194 ms     | 71 ms    | 266 ms |
| 30 s   | 352 ms     | 121 ms   | 457 ms |
| 58 s   | 648 ms     | 221 ms   | 867 ms |

- Each number is its own median, so a row does not add up exactly.
- Before "Guess and check", the clean-up was the slowest step.

### What each trick saves

| Trick                                         | Test                                    | Without | With   |
| --------------------------------------------- | --------------------------------------- | ------- | ------ |
| **Guess and check**, **Read the prompt once** | Clean up 58 s of speech                 | 1618 ms | 221 ms |
| **Guess and check**, **Read the prompt once** | Clean up a short sentence, median of 58 | 80 ms   | 19 ms  |
| **Finish at pauses**                          | 58 s of speech                          | 867 ms  | 288 ms |
| **Ready before you speak**                    | Load the clean-up model                 | 1.2 s   | 0 s    |
| **On the GPU**                                | Transcribe 15 s of speech               | 1559 ms | 197 ms |

- "Guess and check" gave the same text in all 63 test texts. Nearly all of the gain comes from it: with the prompt read once but no guesses, the clean-up was not faster overall.
- The model has to be unpacked for it, so the app needs about 0.7 GB more memory (one run).
- The warm-up matters most when a new version starts for the first time. Then the first clean-up took 5.3 s, seen once.

### Accuracy

| Test                         | Data                                                                                                  | Result                                                                                                                                                              |
| ---------------------------- | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Speech model                 | 120 clips: 40 each from AMI (meetings), Earnings22 (business calls) and Common Voice (read sentences) | 9.0 wrong words per 100 with Cohere Transcribe, 12.3 with Nemotron, a model made for live words                                                                     |
| Clean-up model               | 58 sentences written for this test                                                                    | 57 right                                                                                                                                                            |
| Hold the last sentence       | 4 recordings and 7 texts with a correction near the split                                             | 11 of 11 right                                                                                                                                                      |
| Hear the last sentence twice | One recording with "No, to David by Friday" right after a split, started at 27 and 13 points          | 13 of 27 wrong without the sentence before, such as "today" for "to David", 0 of 13 with it. In 45 runs with 5 other recordings, all were right with and without it |
| Silero VAD                   | The 30 labeled recordings of the TEN VAD test set, 262 s                                              | Scores a moment of speech above a moment of silence in 95.7% of cases, TEN VAD in 94.9%                                                                             |
| The same with noise          | The same recordings with noise 10 dB below the speech                                                 | 94.1%, TEN VAD 90.5%                                                                                                                                                |

These sets are small, and none of them has the voice or the microphone of the person who uses the app.
