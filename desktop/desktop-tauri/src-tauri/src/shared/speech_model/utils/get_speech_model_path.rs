use std::path::PathBuf;

use anyhow::Result;
use tauri::{AppHandle, Manager};

use crate::shared::speech_model::constants::speech_model::SPEECH_MODEL_FILE_NAME;

pub fn get_speech_model_path(app: &AppHandle) -> Result<PathBuf> {
    Ok(app
        .path()
        .app_local_data_dir()?
        .join("speech-models")
        .join(SPEECH_MODEL_FILE_NAME))
}
