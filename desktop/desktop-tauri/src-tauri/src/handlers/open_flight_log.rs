use std::sync::Arc;

use tauri::{AppHandle, State};
use tauri_plugin_dialog::DialogExt;

use crate::shared::flight_log::types::current_flight_log::CurrentFlightLog;
use crate::shared::flight_log::types::flight_log_summary::FlightLogSummary;
use crate::shared::flight_log::utils::read_flight_log::read_flight_log;

// The file dialog opens from Rust, so the web page never gets access to the file system
#[tauri::command(async)]
pub fn open_flight_log(
    app: AppHandle,
    current_flight_log: State<CurrentFlightLog>,
) -> Result<Option<FlightLogSummary>, String> {
    let Some(file) = app
        .dialog()
        .file()
        .add_filter("PX4 flight log", &["ulg"])
        .blocking_pick_file()
    else {
        return Ok(None);
    };
    let path = file.into_path().map_err(|error| error.to_string())?;
    let flight_log = read_flight_log(&path).map_err(|error| format!("{error:#}"))?;
    let summary = flight_log.summarize();
    *current_flight_log
        .0
        .lock()
        .map_err(|error| error.to_string())? = Some(Arc::new(flight_log));
    Ok(Some(summary))
}
