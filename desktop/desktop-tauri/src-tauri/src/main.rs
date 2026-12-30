#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
#![deny(dead_code)]
#![deny(unreachable_code)]
#![forbid(unsafe_code)]
#![forbid(unused_must_use)]

mod handlers;
mod shared;

use std::sync::Mutex;
use std::sync::mpsc::{Sender, channel};
use std::thread;
use std::time::Duration;

use anyhow::Result;
use tauri::{Manager, RunEvent, WindowEvent};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};

use crate::shared::dictation::types::dictation_command::DictationCommand;
use crate::shared::dictation::types::dictation_status::DictationStatus;
use crate::shared::dictation::utils::run_dictation::run_dictation;
use crate::shared::tray::utils::create_tray::create_tray;
use crate::shared::window::utils::create_preview::create_preview;
use crate::shared::window::utils::show_window::show_window;

const SHORTCUT: &str = "Alt+Shift+Space";
const QUIT_TIMEOUT: Duration = Duration::from_secs(3);

fn main() -> Result<()> {
    let (commands, received_commands) = channel();
    let (finished, wait_for_finish) = channel::<()>();
    tauri::Builder::default()
        .plugin(tauri_plugin_clipboard_manager::init())
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .manage(commands)
        .manage(Mutex::new(DictationStatus::Loading))
        .invoke_handler(tauri::generate_handler![
            handlers::copy_text::copy_text,
            handlers::download_models::download_models,
            handlers::get_status::get_status,
        ])
        .setup(move |app| {
            create_tray(app.handle())?;
            create_preview(app.handle())?;
            let handle = app.handle().clone();
            thread::spawn(move || {
                run_dictation(&handle, &received_commands);
                drop(finished);
            });
            app.global_shortcut()
                .on_shortcut(SHORTCUT, |app, _, event| {
                    let command = match event.state {
                        ShortcutState::Pressed => DictationCommand::StartRecording,
                        ShortcutState::Released => DictationCommand::StopRecording,
                    };
                    let _ = app.state::<Sender<DictationCommand>>().send(command);
                })?;
            show_window(app.handle());
            Ok(())
        })
        .on_window_event(|window, event| {
            // The app keeps listening for the shortcut from the menu bar
            if let WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .build(tauri::generate_context!())?
        .run(move |app, event| match event {
            // The GPU library crashes at exit while models are still loaded
            RunEvent::Exit => {
                let _ = app
                    .state::<Sender<DictationCommand>>()
                    .send(DictationCommand::Quit);
                let _ = wait_for_finish.recv_timeout(QUIT_TIMEOUT);
            }
            // A click on the Dock icon brings back the closed window
            #[cfg(target_os = "macos")]
            RunEvent::Reopen { .. } => show_window(app),
            _ => {}
        });
    Ok(())
}
