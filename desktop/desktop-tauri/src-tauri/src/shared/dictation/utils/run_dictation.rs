use std::path::Path;
use std::sync::mpsc::{Receiver, RecvTimeoutError};
use std::time::Duration;

use anyhow::{Result, anyhow};
use tauri::{AppHandle, Emitter};
use tauri_plugin_clipboard_manager::ClipboardExt;
use transcribe_cpp::{Model, Session};

use crate::shared::audio::types::recorder::{Recorder, Recording};
use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::utils::set_status::set_status;
use crate::shared::dictation::utils::transcribe::transcribe;
use crate::shared::speech_model::utils::download_speech_model::download_speech_model;
use crate::shared::speech_model::utils::get_speech_model_path::get_speech_model_path;

const LEVEL_INTERVAL: Duration = Duration::from_millis(50);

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
    let mut recorder: Option<Recorder> = None;

    loop {
        let command = if let Some(recorder) = &recorder {
            match commands.recv_timeout(LEVEL_INTERVAL) {
                Ok(command) => command,
                Err(RecvTimeoutError::Timeout) if recorder.get_interruption().is_some() => {
                    DictationCommand::StopRecording
                }
                Err(RecvTimeoutError::Timeout) => {
                    let level = recorder.get_level();
                    set_status(app, DictationStatus::Recording { level });
                    continue;
                }
                Err(RecvTimeoutError::Disconnected) => return,
            }
        } else {
            match commands.recv() {
                Ok(command) => command,
                Err(_) => return,
            }
        };
        match command {
            DictationCommand::DownloadModel if session.is_none() => {
                set_status(app, DictationStatus::Downloading { progress: 0.0 });
                let on_progress =
                    |progress| set_status(app, DictationStatus::Downloading { progress });
                match download_speech_model(&model_path, on_progress) {
                    Ok(()) => session = load_session(app, &model_path),
                    Err(error) => set_status(app, needs_model(Some(error))),
                }
                discard_waiting(commands);
            }
            DictationCommand::StartRecording if session.is_some() && recorder.is_none() => {
                match Recorder::start() {
                    Ok(new_recorder) => {
                        recorder = Some(new_recorder);
                        set_status(app, DictationStatus::Recording { level: 0.0 });
                    }
                    Err(error) => set_status(app, ready(Some(error))),
                }
            }
            DictationCommand::StopRecording => {
                if let (Some(session), Some(recorder)) = (&mut session, recorder.take()) {
                    set_status(app, DictationStatus::Transcribing);
                    let interruption = recorder.get_interruption().map(|reason| anyhow!(reason));
                    let result = deliver(app, session, &recorder.finish());
                    set_status(app, ready(interruption.or(result.err())));
                    discard_waiting(commands);
                }
            }
            DictationCommand::DownloadModel | DictationCommand::StartRecording => {}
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

fn deliver(app: &AppHandle, session: &mut Session, recording: &Recording) -> Result<()> {
    let transcript = transcribe(session, recording)?;
    app.emit("transcript", &transcript)?;
    app.clipboard().write_text(transcript.text)?;
    Ok(())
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
