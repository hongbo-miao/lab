use std::path::Path;
use std::sync::mpsc::Receiver;

use anyhow::{Result, bail};
use tauri::{AppHandle, Emitter};
use tauri_plugin_clipboard_manager::ClipboardExt;
use transcribe_cpp::{Model, Session};

use crate::shared::audio::types::recorder::Recording;
use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::utils::paste::paste;
use crate::shared::dictation::utils::record::record;
use crate::shared::dictation::utils::set_status::set_status;
use crate::shared::dictation::utils::transcribe::transcribe;
use crate::shared::speech_model::utils::download_speech_model::download_speech_model;
use crate::shared::speech_model::utils::get_speech_model_path::get_speech_model_path;
use crate::shared::window::utils::hide_preview::hide_preview;
use crate::shared::window::utils::show_preview::show_preview;

/// Runs on its own thread, which owns the microphone stream and the speech model.
pub fn run_dictation(app: &AppHandle, commands: &Receiver<DictationCommand>) {
    let model_path = match get_speech_model_path(app) {
        Ok(model_path) => model_path,
        Err(error) => return set_status(app, needs_model(Some(error))),
    };
    let mut session = None;
    if model_path.exists() {
        session = load_session(app, &model_path);
        discard_waiting(commands);
    } else {
        set_status(app, needs_model(None));
    }

    while let Ok(command) = commands.recv() {
        match (command, &mut session) {
            (DictationCommand::DownloadModel, None) => {
                set_status(app, DictationStatus::Downloading { progress: 0.0 });
                let on_progress =
                    |progress| set_status(app, DictationStatus::Downloading { progress });
                match download_speech_model(&model_path, on_progress) {
                    Ok(()) => session = load_session(app, &model_path),
                    Err(error) => set_status(app, needs_model(Some(error))),
                }
                discard_waiting(commands);
            }
            (DictationCommand::StartRecording, Some(session)) => {
                let result = dictate(app, session, commands);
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

fn load_session(app: &AppHandle, model_path: &Path) -> Option<Session> {
    set_status(app, DictationStatus::Loading);
    match Model::load(model_path).and_then(|model| model.session()) {
        Ok(session) => {
            set_status(app, ready(None));
            Some(session)
        }
        Err(error) => {
            set_status(app, needs_model(Some(error.into())));
            None
        }
    }
}

fn dictate(
    app: &AppHandle,
    session: &mut Session,
    commands: &Receiver<DictationCommand>,
) -> Result<()> {
    show_preview(app)?;
    let recording = record(app, session, commands)?;
    let result = deliver(app, session, &recording);
    match recording.interruption {
        Some(interruption) => bail!(interruption),
        None => result,
    }
}

fn deliver(app: &AppHandle, session: &mut Session, recording: &Recording) -> Result<()> {
    let transcript = transcribe(session, recording)?;
    app.emit("transcript", &transcript)?;
    app.clipboard().write_text(transcript.text)?;
    paste(app)
}

fn needs_model(error: Option<anyhow::Error>) -> DictationStatus {
    DictationStatus::NeedsModel {
        error: error.map(|error| format!("{error:#}")),
    }
}

fn ready(error: Option<anyhow::Error>) -> DictationStatus {
    DictationStatus::Ready {
        error: error.map(|error| format!("{error:#}")),
    }
}
