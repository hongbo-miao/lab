mod rainflow;
mod recording;

use std::fmt::Write;
use std::fs;
use std::time::Instant;

use anyhow::{Result, bail};

use crate::rainflow::RainflowCounter;
use crate::recording::{FLIGHT_COUNT, SAMPLES_PER_FLIGHT, simulate_flight};

// Damage grows with the stress range to this power, typical for welded or notched metal
const DAMAGE_EXPONENT: i32 = 5;

fn main() -> Result<()> {
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    let arguments: Vec<&str> = arguments.iter().map(String::as_str).collect();
    match arguments[..] {
        ["record", aircraft, recording_path] => record(aircraft.parse()?, recording_path),
        ["count", aircraft, recording_path, cycles_path] => {
            count(aircraft, recording_path, cycles_path)
        }
        _ => bail!("Usage: cycle-counter record AIRCRAFT RECORDING | count AIRCRAFT RECORDING CSV"),
    }
}

/// Stands in for the sensors of a real aircraft.
fn record(aircraft: u64, recording_path: &str) -> Result<()> {
    let bytes: Vec<u8> = (0..FLIGHT_COUNT)
        .flat_map(|flight| simulate_flight(aircraft, flight))
        .flat_map(f32::to_le_bytes)
        .collect();
    fs::write(recording_path, bytes)?;
    Ok(())
}

fn count(aircraft: &str, recording_path: &str, cycles_path: &str) -> Result<()> {
    let start = Instant::now();
    let recording = fs::read(recording_path)?;
    let mut csv = String::from("aircraft,flight,cycle_count,maximum_range,damage\n");
    for (flight, bytes) in recording
        .as_chunks::<{ SAMPLES_PER_FLIGHT * 4 }>()
        .0
        .iter()
        .enumerate()
    {
        let mut counter = RainflowCounter::default();
        for sample in bytes.as_chunks().0 {
            counter.push(f32::from_le_bytes(*sample));
        }
        let cycles = counter.finish();
        let cycle_count: f64 = cycles.iter().map(|(_, count)| f64::from(*count)).sum();
        let maximum_range = cycles.iter().map(|(range, _)| *range).fold(0.0, f32::max);
        let damage: f64 = cycles
            .iter()
            .map(|(range, count)| f64::from(*range).powi(DAMAGE_EXPONENT) * f64::from(*count))
            .sum();
        writeln!(
            csv,
            "{aircraft},{flight},{cycle_count},{maximum_range:.1},{damage:.4e}"
        )?;
    }
    fs::write(cycles_path, csv)?;
    println!(
        "Rust: {} samples in {:.2} s",
        recording.len() / 4,
        start.elapsed().as_secs_f64()
    );
    Ok(())
}
