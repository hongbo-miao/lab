use std::sync::mpsc::{Receiver, RecvTimeoutError};
use std::time::{Duration, Instant};

use anyhow::Result;
use tauri::AppHandle;

use crate::shared::audio::types::recorder::Recorder;
use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::types::dictation_recording::DictationRecording;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::types::finished_speech::FinishedSpeech;
use crate::shared::dictation::utils::finish_part::finish_part;
use crate::shared::dictation::utils::get_agreed_text::get_agreed_text;
use crate::shared::dictation::utils::join_text::join_text;
use crate::shared::dictation::utils::set_status::set_status;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

const UPDATE_INTERVAL: Duration = Duration::from_millis(50);
const MAX_SHORT_PRESS: Duration = Duration::from_millis(400);
const PREVIEW_INTERVAL: Duration = Duration::from_millis(400);

/// Records until the shortcut is released, or pressed again after a short press. Shows a live
/// preview of the words, and finishes long speech in parts, so that little is left to do at the end.
pub fn record(
    app: &AppHandle,
    models: &mut DictationModels,
    commands: &Receiver<DictationCommand>,
    pressed_at: Instant,
) -> Result<DictationRecording> {
    let recorder = Recorder::start()?;
    let mut previewed_at = Instant::now();
    let mut finished_speech = FinishedSpeech::default();
    let mut finished_text = String::new();
    let mut heard_text = String::new();
    let mut text = String::new();
    loop {
        let level = recorder.get_level();
        set_status(
            app,
            DictationStatus::Recording {
                level,
                text: join_text(&finished_text, &text),
            },
        );
        match commands.recv_timeout(UPDATE_INTERVAL) {
            Ok(DictationCommand::ReleaseShortcut(released_at))
                if released_at.duration_since(pressed_at) < MAX_SHORT_PRESS =>
            {
                continue;
            }
            Ok(DictationCommand::PressShortcut(_) | DictationCommand::ReleaseShortcut(_))
            | Err(RecvTimeoutError::Disconnected) => break,
            Ok(DictationCommand::DownloadModels) => continue,
            Err(RecvTimeoutError::Timeout) => {}
        }
        if recorder.get_interruption().is_some() {
            break;
        }
        if previewed_at.elapsed() < PREVIEW_INTERVAL {
            continue;
        }
        let mut samples = recorder.read(finished_speech.sample_count);
        let finished_count = finished_speech.sample_count;
        let is_new_part = finish_part(
            models,
            &samples,
            recorder.sample_rate(),
            &mut finished_speech,
        )
        .unwrap_or_else(|error| {
            eprintln!("Long dictation error: {error:#}");
            false
        });
        if is_new_part {
            samples.drain(..finished_speech.sample_count - finished_count);
            finished_text = join_text(&finished_speech.text, &finished_speech.waiting_text);
            text.clear();
        }
        match transcribe_speech(&mut models.speech, &samples, recorder.sample_rate()) {
            Ok(new_text) => {
                // The newest words can still change, so only words heard twice are shown
                let agreed_text = if is_new_part {
                    &new_text
                } else {
                    get_agreed_text(&heard_text, &new_text)
                };
                if agreed_text.len() > text.len() {
                    text = agreed_text.to_owned();
                }
                heard_text = new_text;
            }
            Err(error) => eprintln!("Live preview error: {error:#}"),
        }
        previewed_at = Instant::now();
    }
    let text = join_text(&finished_text, &text);
    set_status(app, DictationStatus::Transcribing { text });
    Ok(DictationRecording {
        recording: recorder.finish(),
        finished_speech,
    })
}
