use std::sync::mpsc::channel;

use anyhow::{Context, Result};
use enigo::{Direction, Enigo, Key, Keyboard, Settings};
use tauri::AppHandle;

const PASTE_MODIFIER: Key = if cfg!(target_os = "macos") {
    Key::Meta
} else {
    Key::Control
};

/// Pastes the clipboard into the focused app.
pub fn paste(app: &AppHandle) -> Result<()> {
    let (result_sender, result) = channel();
    // macOS only allows reading the keyboard layout on the main thread
    app.run_on_main_thread(move || {
        let _ = result_sender.send(press_paste());
    })?;
    result.recv()?
}

fn press_paste() -> Result<()> {
    let mut enigo = Enigo::new(&Settings::default()).context(
        "The text is on your clipboard. To have it typed for you, allow this app to control the computer",
    )?;
    // The keys of the shortcut can still be down
    enigo.key(Key::Alt, Direction::Release)?;
    enigo.key(Key::Shift, Direction::Release)?;
    enigo.key(PASTE_MODIFIER, Direction::Press)?;
    let result = enigo.key(Key::Unicode('v'), Direction::Click);
    enigo.key(PASTE_MODIFIER, Direction::Release)?;
    Ok(result?)
}
