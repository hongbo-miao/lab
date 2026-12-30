use std::collections::BTreeMap;

use anyhow::{Context, Result, ensure};
use px4_ulog::full_parser::SomeVec;

use crate::shared::flight_log::types::flight_log_summary::{FlightLogSummary, TopicSummary};
use crate::shared::flight_log::types::series::Series;
use crate::shared::flight_log::utils::downsample::downsample;
use crate::shared::flight_log::utils::get_value::get_value;

pub struct Topic {
    pub times: Vec<f64>,
    pub fields: BTreeMap<String, SomeVec>,
}

pub struct FlightLog {
    pub file_name: String,
    pub is_incomplete: bool,
    pub topics: BTreeMap<String, Topic>,
    pub skipped_topic_names: Vec<String>,
}

impl FlightLog {
    pub fn summarize(&self) -> FlightLogSummary {
        FlightLogSummary {
            file_name: self.file_name.clone(),
            duration_seconds: self
                .topics
                .values()
                .filter_map(|topic| topic.times.last().copied())
                .fold(0.0, f64::max),
            sample_count: self.topics.values().map(|topic| topic.times.len()).sum(),
            is_incomplete: self.is_incomplete,
            topics: self
                .topics
                .iter()
                .map(|(name, topic)| TopicSummary {
                    name: name.clone(),
                    sample_count: topic.times.len(),
                    field_names: topic.fields.keys().cloned().collect(),
                })
                .collect(),
            skipped_topic_names: self.skipped_topic_names.clone(),
        }
    }

    pub fn get_series(
        &self,
        topic_name: &str,
        field_name: &str,
        start: f64,
        end: f64,
        bucket_count: usize,
    ) -> Result<Series> {
        ensure!(start < end, "The start time must be before the end time");
        ensure!(bucket_count > 0, "The bucket count must be positive");
        let topic = self
            .topics
            .get(topic_name)
            .with_context(|| format!("Unknown topic {topic_name}"))?;
        let field = topic
            .fields
            .get(field_name)
            .with_context(|| format!("Unknown field {topic_name}.{field_name}"))?;
        // Keep one sample on each side so the line reaches the edges of the chart
        let first = topic
            .times
            .partition_point(|time| *time < start)
            .saturating_sub(1);
        let last = (topic.times.partition_point(|time| *time <= end) + 1).min(topic.times.len());
        let samples = (first..last)
            .filter_map(|index| Some((topic.times[index], get_value(field, index)?)))
            .collect::<Vec<_>>();
        Ok(downsample(&samples, bucket_count))
    }
}
