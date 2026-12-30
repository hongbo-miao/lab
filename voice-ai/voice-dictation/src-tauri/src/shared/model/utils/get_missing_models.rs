use anyhow::Result;
use tauri::AppHandle;

use crate::shared::model::constants::clean_up_model::CLEAN_UP_MODEL;
use crate::shared::model::constants::speech_model::SPEECH_MODEL;
use crate::shared::model::constants::voice_detection_model::VOICE_DETECTION_MODEL;
use crate::shared::model::types::model_file::ModelFile;
use crate::shared::model::utils::get_model_path::get_model_path;

pub fn get_missing_models(app: &AppHandle) -> Result<Vec<ModelFile>> {
    let mut missing_models = Vec::new();
    for model in [SPEECH_MODEL, VOICE_DETECTION_MODEL, CLEAN_UP_MODEL] {
        if !get_model_path(app, &model)?.exists() {
            missing_models.push(model);
        }
    }
    Ok(missing_models)
}
