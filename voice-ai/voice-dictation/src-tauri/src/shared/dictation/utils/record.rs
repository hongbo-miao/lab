use std::sync::mpsc::{Receiver, RecvTimeoutError};
use std::time::{Duration, Instant};

use anyhow::Result;
use tauri::AppHandle;
use transcribe_cpp::Session;

use crate::shared::audio::types::recorder::{Recorder, Recording};
use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::utils::get_agreed_text::get_agreed_text;
use crate::shared::dictation::utils::set_status::set_status;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

const UPDATE_INTERVAL: Duration = Duration::from_millis(50);
const PREVIEW_INTERVAL: Duration = Duration::from_millis(400);

/// Records until the shortcut is released, and shows a live preview of the words.
pub fn record(
    app: &AppHandle,
    session: &mut Session,
    commands: &Receiver<DictationCommand>,
) -> Result<Recording> {
    let recorder = Recorder::start()?;
    let mut previewed_at = Instant::now();
    let mut heard_text = String::new();
    let mut text = String::new();
    loop {
        let level = recorder.get_level();
        set_status(
            app,
            DictationStatus::Recording {
                level,
                text: text.clone(),
            },
        );
        match commands.recv_timeout(UPDATE_INTERVAL) {
            Ok(DictationCommand::StopRecording) | Err(RecvTimeoutError::Disconnected) => break,
            Ok(_) => continue,
            Err(RecvTimeoutError::Timeout) => {}
        }
        if recorder.get_interruption().is_some() {
            break;
        }
        if previewed_at.elapsed() < PREVIEW_INTERVAL {
            continue;
        }
        match transcribe_speech(session, &recorder.read(), recorder.sample_rate()) {
            Ok(new_text) => {
                // The newest words can still change, so only words heard twice are shown
                let agreed_text = get_agreed_text(&heard_text, &new_text);
                if agreed_text.len() > text.len() {
                    text = agreed_text.to_owned();
                }
                heard_text = new_text;
            }
            Err(error) => eprintln!("Live preview error: {error:#}"),
        }
        previewed_at = Instant::now();
    }
    set_status(app, DictationStatus::Transcribing { text });
    Ok(recorder.finish())
}
