use std::sync::mpsc::Receiver;
use std::time::Instant;

use anyhow::{Result, bail};
use tauri::{AppHandle, Emitter};
use tauri_plugin_clipboard_manager::ClipboardExt;

use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::types::dictation_recording::DictationRecording;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::utils::paste::paste;
use crate::shared::dictation::utils::record::record;
use crate::shared::dictation::utils::set_status::set_status;
use crate::shared::dictation::utils::transcribe::transcribe;
use crate::shared::model::utils::download_missing_models::download_missing_models;
use crate::shared::model::utils::get_missing_models::get_missing_models;
use crate::shared::window::utils::hide_preview::hide_preview;
use crate::shared::window::utils::show_preview::show_preview;

/// Runs on its own thread, which owns the microphone stream and the models.
pub fn run_dictation(app: &AppHandle, commands: &Receiver<DictationCommand>) {
    let mut models = load_models(app);
    discard_waiting(commands);

    while let Ok(command) = commands.recv() {
        match (command, &mut models) {
            (DictationCommand::DownloadModels, None) => {
                set_status(app, DictationStatus::Downloading { progress: 0.0 });
                let on_progress =
                    |progress| set_status(app, DictationStatus::Downloading { progress });
                match download_missing_models(app, on_progress) {
                    Ok(()) => models = load_models(app),
                    Err(error) => set_status(app, needs_models(app, Some(error))),
                }
                discard_waiting(commands);
            }
            (DictationCommand::PressShortcut(pressed_at), Some(models)) => {
                let result = dictate(app, models, commands, pressed_at);
                hide_preview(app);
                set_status(app, ready(result.err()));
                discard_waiting(commands);
            }
            _ => {}
        }
    }
}

/// Drops shortcut presses made during slow work, so that recording never starts after the release.
fn discard_waiting(commands: &Receiver<DictationCommand>) {
    while commands.try_recv().is_ok() {}
}

fn load_models(app: &AppHandle) -> Option<DictationModels> {
    if !matches!(get_missing_models(app), Ok(models) if models.is_empty()) {
        set_status(app, needs_models(app, None));
        return None;
    }
    set_status(app, DictationStatus::Loading);
    match DictationModels::load(app) {
        Ok(models) => {
            set_status(app, ready(None));
            Some(models)
        }
        Err(error) => {
            set_status(app, needs_models(app, Some(error)));
            None
        }
    }
}

fn dictate(
    app: &AppHandle,
    models: &mut DictationModels,
    commands: &Receiver<DictationCommand>,
    pressed_at: Instant,
) -> Result<()> {
    show_preview(app)?;
    let recording = record(app, models, commands, pressed_at)?;
    let interruption = recording.recording.interruption.clone();
    let result = deliver(app, models, recording);
    match interruption {
        Some(interruption) => bail!(interruption),
        None => result,
    }
}

fn deliver(
    app: &AppHandle,
    models: &mut DictationModels,
    recording: DictationRecording,
) -> Result<()> {
    let transcript = transcribe(models, recording)?;
    app.emit("transcript", &transcript)?;
    app.clipboard().write_text(transcript.text)?;
    paste(app)
}

fn needs_models(app: &AppHandle, error: Option<anyhow::Error>) -> DictationStatus {
    let missing_models = get_missing_models(app).unwrap_or_default();
    DictationStatus::NeedsModels {
        bytes: missing_models.iter().map(|model| model.bytes).sum(),
        error: error.map(|error| format!("{error:#}")),
    }
}

fn ready(error: Option<anyhow::Error>) -> DictationStatus {
    DictationStatus::Ready {
        error: error.map(|error| format!("{error:#}")),
    }
}
