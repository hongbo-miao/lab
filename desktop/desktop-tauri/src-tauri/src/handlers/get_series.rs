use tauri::State;

use crate::shared::flight_log::types::current_flight_log::CurrentFlightLog;
use crate::shared::flight_log::types::series::Series;

#[tauri::command(async)]
pub fn get_series(
    current_flight_log: State<CurrentFlightLog>,
    topic_name: &str,
    field_name: &str,
    start: f64,
    end: f64,
    bucket_count: usize,
) -> Result<Series, String> {
    let flight_log = current_flight_log
        .0
        .lock()
        .map_err(|error| error.to_string())?
        .clone()
        .ok_or("No flight log is open")?;
    flight_log
        .get_series(topic_name, field_name, start, end, bucket_count)
        .map_err(|error| format!("{error:#}"))
}
