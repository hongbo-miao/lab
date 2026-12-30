use tauri::{AppHandle, WebviewUrl, WebviewWindowBuilder};

use crate::shared::window::constants::preview_window::{
    PREVIEW_WINDOW_HEIGHT, PREVIEW_WINDOW_LABEL, PREVIEW_WINDOW_WIDTH,
};

/// Creates the hidden bar that shows the live words over other apps.
pub fn create_preview(app: &AppHandle) -> tauri::Result<()> {
    WebviewWindowBuilder::new(
        app,
        PREVIEW_WINDOW_LABEL,
        WebviewUrl::App("preview.html".into()),
    )
    .title("Voice Dictation Preview")
    .inner_size(PREVIEW_WINDOW_WIDTH, PREVIEW_WINDOW_HEIGHT)
    .visible(false)
    .focused(false)
    .focusable(false)
    .resizable(false)
    .decorations(false)
    .transparent(true)
    .shadow(false)
    .always_on_top(true)
    .visible_on_all_workspaces(true)
    .skip_taskbar(true)
    .build()?;
    Ok(())
}
