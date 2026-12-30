use std::io::Write;

use anyhow::Result;
use tempfile::NamedTempFile;

use super::read_flight_log;
use crate::shared::flight_log::types::flight_log::FlightLog;
use crate::shared::flight_log::utils::create_test_log::create_test_log;

fn read(bytes: &[u8]) -> Result<FlightLog> {
    let mut file = NamedTempFile::new()?;
    file.write_all(bytes)?;
    read_flight_log(file.path())
}

fn create_log() -> Vec<u8> {
    create_test_log(&[
        (
            "battery",
            &[
                (2_000_000, 12.0),
                (3_000_000, f32::NAN),
                (4_000_000, 11.0),
                (5_000_000, 10.0),
            ],
        ),
        ("altitude", &[(1_000_000, 0.0), (6_000_000, 5.0)]),
        ("frozen", &[(0, 1.0), (0, 2.0)]),
    ])
}

#[test]
fn summarizes_a_log() -> Result<()> {
    let summary = read(&create_log())?.summarize();
    assert_eq!(summary.duration_seconds, 5.0);
    assert_eq!(summary.sample_count, 6);
    assert!(!summary.is_incomplete);
    assert_eq!(summary.topics[1].name, "battery");
    assert_eq!(summary.topics[1].field_names, ["value"]);
    assert_eq!(summary.skipped_topic_names, ["frozen"]);
    Ok(())
}

#[test]
fn gets_a_time_range_without_invalid_values() -> Result<()> {
    let log = read(&create_log())?;
    let series = log.get_series("battery", "value", 0.0, 5.0, 100)?;
    assert_eq!(series.times, [1.0, 3.0, 4.0]);
    assert_eq!(series.values, [12.0, 11.0, 10.0]);
    let series = log.get_series("battery", "value", 3.5, 3.6, 100)?;
    assert_eq!(series.times, [3.0, 4.0]);
    assert!(log.get_series("battery", "missing", 0.0, 5.0, 100).is_err());
    Ok(())
}

#[test]
fn reads_a_log_cut_off_by_a_power_loss() -> Result<()> {
    let bytes = create_log();
    let log = read(&bytes[..bytes.len() - 5])?;
    assert!(log.is_incomplete);
    assert!(log.topics.contains_key("battery"));
    Ok(())
}

#[test]
fn rejects_other_files() {
    assert!(read(b"not a flight log").is_err());
    assert!(read(b"").is_err());
}
