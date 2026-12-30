#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
#![deny(dead_code)]
#![deny(unreachable_code)]
#![forbid(unsafe_code)]
#![forbid(unused_must_use)]

mod handlers;
mod shared;

use anyhow::Result;

use crate::shared::flight_log::types::current_flight_log::CurrentFlightLog;

fn main() -> Result<()> {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(CurrentFlightLog::default())
        .invoke_handler(tauri::generate_handler![
            handlers::get_series::get_series,
            handlers::open_flight_log::open_flight_log,
        ])
        .run(tauri::generate_context!())?;
    Ok(())
}
