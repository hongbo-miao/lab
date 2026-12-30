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
