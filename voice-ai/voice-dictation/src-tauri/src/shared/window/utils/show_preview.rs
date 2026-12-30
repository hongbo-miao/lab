use anyhow::{Context, Result};
use tauri::{AppHandle, LogicalPosition, Manager};

use crate::shared::window::constants::preview_window::{
    PREVIEW_WINDOW_HEIGHT, PREVIEW_WINDOW_LABEL, PREVIEW_WINDOW_WIDTH,
};

const BOTTOM_MARGIN: f64 = 48.0;

/// Shows the live words at the bottom of the screen with the pointer, without taking the focus.
pub fn show_preview(app: &AppHandle) -> Result<()> {
    let window = app
        .get_webview_window(PREVIEW_WINDOW_LABEL)
        .context("The preview window is missing")?;
    let pointer = app.cursor_position()?;
    let monitor = match app.monitor_from_point(pointer.x, pointer.y)? {
        Some(monitor) => Some(monitor),
        None => app.primary_monitor()?,
    };
    if let Some(monitor) = monitor {
        let scale = monitor.scale_factor();
        let position = monitor.work_area().position.to_logical::<f64>(scale);
        let size = monitor.work_area().size.to_logical::<f64>(scale);
        let preview_position = LogicalPosition::new(
            position.x + (size.width - PREVIEW_WINDOW_WIDTH) / 2.0,
            position.y + size.height - PREVIEW_WINDOW_HEIGHT - BOTTOM_MARGIN,
        );
        window.set_position(preview_position.to_physical::<i32>(scale))?;
    }
    window.show()?;
    // Clicks go to the app behind
    window.set_ignore_cursor_events(true)?;
    Ok(())
}
