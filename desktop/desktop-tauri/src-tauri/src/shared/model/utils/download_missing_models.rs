use anyhow::Result;
use tauri::AppHandle;

use crate::shared::model::utils::download_model::download_model;
use crate::shared::model::utils::get_missing_models::get_missing_models;
use crate::shared::model::utils::get_model_path::get_model_path;

pub fn download_missing_models(app: &AppHandle, mut on_progress: impl FnMut(f64)) -> Result<()> {
    let models = get_missing_models(app)?;
    let total_bytes = models.iter().map(|model| model.bytes).sum::<u64>() as f64;
    let mut finished_bytes = 0;
    for model in models {
        download_model(&model, &get_model_path(app, &model)?, |progress| {
            on_progress((finished_bytes as f64 + progress * model.bytes as f64) / total_bytes);
        })?;
        finished_bytes += model.bytes;
    }
    Ok(())
}
