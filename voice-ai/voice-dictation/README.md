# Voice Dictation

Hold <kbd>Alt</kbd> <kbd>Shift</kbd> <kbd>Space</kbd> in any app and speak. The text goes where the cursor is. Everything runs on the computer.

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
- Speech longer than 20 seconds is split at the longest pause, and the part before it is finished while you speak. So the wait on release stays short.
- Whispy Cleanup removes filler words and applies spoken corrections: "Send the report to Anna, no, to David" becomes "Send the report to David".
- macOS asks for the microphone and Accessibility permissions. Without Accessibility, the text stays on the clipboard.

## How each approach works

| Approach                        | In plain words                                                                                                                                                             |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **On this computer**            | Ask someone in the room instead of calling abroad. No sound is sent over the internet, so there is no network wait.                                                        |
| **Ready before you speak**      | Keep the kitchen open instead of unlocking it for every order. The models stay loaded, and the floating bar is only hidden.                                                |
| **Warm-up**                     | Start the engine before the passenger gets in. The first run prepares the GPU, so the app cleans up "Hello." once while it starts.                                         |
| **On the GPU**                  | Many cooks instead of a few. Both big models run on the GPU of the Mac through Metal.                                                                                      |
| **Packed models**               | Round the numbers in the models to 4 or 8 bits. There is less to move through memory for every word.                                                                       |
| **Small specialist**            | Ask a proofreader, not a professor. The clean-up model is small and was only trained to clean up dictated text.                                                            |
| **Listen while you speak**      | Take notes during the talk, not after it. The app hears the recording again 400 ms after the last time, although Cohere Transcribe can only read finished recordings.      |
| **Show what two runs agree on** | The newest word can still change, because the rest of it was not spoken yet. Waiting for a second opinion keeps the words from flickering.                                 |
| **One model for both**          | The live words and the final text come from the same model, so the text hardly changes on release.                                                                         |
| **Finish at pauses**            | Wash the dishes while you cook. After 20 seconds, the part before the longest pause is transcribed and cleaned while you still speak, so only the rest is left on release. |
| **Cut at the longest pause**    | Cut the cake between the slices. Silero VAD finds where nobody speaks, so that no word is cut in half.                                                                     |
| **Hold the last sentence**      | Do not seal the envelope yet. People pause before they correct themselves, so the last sentence of a part waits for the next one.                                          |
| **Check before finishing**      | Clean the part with and without its last sentence. If the start comes out differently, the last sentence corrects it, and both wait.                                       |
| **Paste, not type**             | Put down the whole page instead of writing it letter by letter.                                                                                                            |

## Results

Measured on an Apple M5 Pro with our own recordings of the computer voices of macOS. Median of 5 runs, except where noted.

### From release to cleaned text

| Speech | Everything after release | Finish at pauses |
| ------ | ------------------------ | ---------------- |
| 4 s    | 213 ms                   | 319 ms           |
| 15 s   | 578 ms                   | 665 ms           |
| 30 s   | 1141 ms                  | 539 ms           |
| 58 s   | 2250 ms                  | 903 ms           |

- The text was the same in all 20 runs.
- "Finish at pauses" is what the app does, so it also shows live words while the person speaks. Short speech is not split, and takes about 0.1 s longer, partly because the last run for the live words has to end first.
- While a part is finished, the live words stand still for about 1 s.

### Where the time goes

Everything after release, without live words:

| Speech | Transcribe | Read the text to clean | Write the cleaned text | Total   |
| ------ | ---------- | ---------------------- | ---------------------- | ------- |
| 4 s    | 91 ms      | 35 ms                  | 92 ms                  | 219 ms  |
| 15 s   | 197 ms     | 50 ms                  | 330 ms                 | 575 ms  |
| 30 s   | 349 ms     | 60 ms                  | 718 ms                 | 1127 ms |
| 58 s   | 667 ms     | 91 ms                  | 1655 ms                | 2398 ms |

- Each number is its own median, so a row does not add up exactly.
- Writing the cleaned text takes the longest, because the model writes it piece by piece. Reading it takes much less, because the model reads all of it at once.

### What each trick saves

| Trick                      | Test                                   | Without | With   |
| -------------------------- | -------------------------------------- | ------- | ------ |
| **Finish at pauses**       | 58 s of speech                         | 2250 ms | 903 ms |
| **Ready before you speak** | Load both models                       | 771 ms  | 0 ms   |
| **On the GPU**             | Transcribe 15 s of speech              | 1559 ms | 197 ms |
| **On the GPU**             | Read the text to clean, 15 s of speech | 297 ms  | 50 ms  |
| **On the GPU**             | Write the cleaned text, 15 s of speech | 335 ms  | 330 ms |
| **Warm-up**                | Clean up 4 s of speech                 | 136 ms  | 126 ms |

- The warm-up matters most when a new version starts for the first time. Then the first clean-up took 5.3 s, seen once.
- The GPU does not write faster than the CPU, because each piece of text is little work and has to wait for the one before it.

### Accuracy

| Test                   | Data                                                                                                  | Result                                                                                          |
| ---------------------- | ----------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Speech model           | 120 clips: 40 each from AMI (meetings), Earnings22 (business calls) and Common Voice (read sentences) | 9.0 wrong words per 100 with Cohere Transcribe, 12.3 with Nemotron, a model made for live words |
| Clean-up model         | 58 sentences written for this test                                                                    | 57 right                                                                                        |
| Hold the last sentence | 4 recordings and 7 texts with a correction near the split                                             | 11 of 11 right                                                                                  |
| Silero VAD             | The 30 labeled recordings of the TEN VAD test set, 262 s                                              | Scores a moment of speech above a moment of silence in 95.7% of cases, TEN VAD in 94.9%         |
| The same with noise    | The same recordings with noise 10 dB below the speech                                                 | 94.1%, TEN VAD 90.5%                                                                            |

These sets are small, and none of them has the voice or the microphone of the person who uses the app.
