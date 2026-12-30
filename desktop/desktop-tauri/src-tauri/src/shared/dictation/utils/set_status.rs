use std::sync::Mutex;

use tauri::{AppHandle, Emitter, Manager};

use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::tray::constants::tray_id::TRAY_ID;

pub fn set_status(app: &AppHandle, status: DictationStatus) {
    let title = match status {
        DictationStatus::Recording { .. } => Some("Listening"),
        DictationStatus::Transcribing { .. } => Some("Writing"),
        _ => None,
    };
    if let Some(tray) = app.tray_by_id(TRAY_ID) {
        let _ = tray.set_title(title);
    }
    if let Ok(mut current_status) = app.state::<Mutex<DictationStatus>>().lock() {
        *current_status = status.clone();
    }
    let _ = app.emit("status", status);
}
