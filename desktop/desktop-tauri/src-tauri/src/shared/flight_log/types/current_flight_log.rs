use std::sync::{Arc, Mutex};

use crate::shared::flight_log::types::flight_log::FlightLog;

#[derive(Default)]
pub struct CurrentFlightLog(pub Mutex<Option<Arc<FlightLog>>>);
