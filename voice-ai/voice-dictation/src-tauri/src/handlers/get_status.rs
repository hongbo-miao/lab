use std::sync::Mutex;

use tauri::State;

use crate::shared::dictation::types::dictation_status::DictationStatus;

#[tauri::command]
pub fn get_status(status: State<Mutex<DictationStatus>>) -> Result<DictationStatus, String> {
    Ok(status.lock().map_err(|error| error.to_string())?.clone())
}
