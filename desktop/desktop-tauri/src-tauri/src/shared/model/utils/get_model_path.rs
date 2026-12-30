use std::path::PathBuf;

use anyhow::Result;
use tauri::{AppHandle, Manager};

use crate::shared::model::types::model_file::ModelFile;

pub fn get_model_path(app: &AppHandle, model: &ModelFile) -> Result<PathBuf> {
    Ok(app
        .path()
        .app_local_data_dir()?
        .join("speech-models")
        .join(model.name))
}
