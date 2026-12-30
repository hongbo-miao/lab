use tauri::{AppHandle, Manager};

use crate::shared::window::constants::preview_window::PREVIEW_WINDOW_LABEL;

pub fn hide_preview(app: &AppHandle) {
    if let Some(window) = app.get_webview_window(PREVIEW_WINDOW_LABEL) {
        let _ = window.hide();
    }
}
