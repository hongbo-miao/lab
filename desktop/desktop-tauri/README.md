# Voice Dictation

Hold <kbd>Alt</kbd> <kbd>Shift</kbd> <kbd>Space</kbd> in any app and speak. The text goes where the cursor is. Everything runs on the computer.

```mermaid
flowchart LR
    shortcut["Global shortcut"] --> dictation["Dictation thread<br/>Rust, Tauri"]
    microphone["Microphone"] --> dictation
    dictation -- "while speaking" --> preview["Nemotron Unified ASR<br/>transcribe.cpp"]
    preview -- "live words" --> bar["Floating bar<br/>Svelte"]
    dictation -- "on release" --> speech["Cohere Transcribe<br/>transcribe.cpp"]
    speech -- "spoken text" --> cleaner["Whispy Cleanup<br/>Candle"]
    cleaner -- "final text" --> paste["Clipboard and paste"]
    cleaner -- "final text" --> window["Main window<br/>Svelte"]
```

- The main window downloads the models from Hugging Face on first use.
- Whispy Cleanup removes filler words and applies spoken corrections: "Send the report to Anna, no, to David" becomes "Send the report to David".
- macOS asks for the microphone and Accessibility permissions. Without Accessibility, the text stays on the clipboard.
