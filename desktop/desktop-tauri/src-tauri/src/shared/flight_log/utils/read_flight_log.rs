use std::collections::BTreeMap;
use std::path::Path;

use anyhow::{Context, Result};
use px4_ulog::full_parser::{SomeVec, read_file};

use crate::shared::flight_log::types::flight_log::{FlightLog, Topic};

const MICROSECONDS_PER_SECOND: f64 = 1_000_000.0;

pub fn read_flight_log(path: &Path) -> Result<FlightLog> {
    let parsed = read_file(path.to_str().context("The file path is not valid UTF-8")?)
        .context("Failed to read the flight log")?;

    let mut timed_topics = Vec::new();
    let mut skipped_topic_names = Vec::new();
    for (message_name, instances) in parsed.messages {
        let has_many_instances = instances.len() > 1;
        for (id, mut fields) in instances {
            let name = if has_many_instances {
                format!("{message_name}[{}]", id.value())
            } else {
                message_name.clone()
            };
            // Some firmware logs topics whose clock never moves, which can't be plotted over time
            match fields.remove("timestamp") {
                Some(SomeVec::UInt64(timestamps))
                    if timestamps.is_sorted() && timestamps.first() < timestamps.last() =>
                {
                    fields.retain(|_, values| !matches!(values, SomeVec::Char(_)));
                    timed_topics.push((name, timestamps, fields));
                }
                _ => skipped_topic_names.push(name),
            }
        }
    }
    skipped_topic_names.sort();

    let start = timed_topics
        .iter()
        .filter_map(|(_, timestamps, _)| timestamps.first().copied())
        .min()
        .context("The flight log has no data to plot")?;

    let topics = timed_topics
        .into_iter()
        .map(|(name, timestamps, fields)| {
            let topic = Topic {
                times: timestamps
                    .into_iter()
                    .map(|timestamp| (timestamp - start) as f64 / MICROSECONDS_PER_SECOND)
                    .collect(),
                fields: fields.into_iter().collect(),
            };
            (name, topic)
        })
        .collect::<BTreeMap<_, _>>();

    Ok(FlightLog {
        file_name: path
            .file_name()
            .map(|name| name.to_string_lossy().into_owned())
            .unwrap_or_default(),
        is_incomplete: parsed.completeness.is_incomplete(),
        topics,
        skipped_topic_names,
    })
}

#[cfg(test)]
#[path = "read_flight_log_test.rs"]
mod tests;
