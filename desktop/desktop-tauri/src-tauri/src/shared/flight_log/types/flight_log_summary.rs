use serde::Serialize;

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FlightLogSummary {
    pub file_name: String,
    pub duration_seconds: f64,
    pub sample_count: usize,
    pub is_incomplete: bool,
    pub topics: Vec<TopicSummary>,
    pub skipped_topic_names: Vec<String>,
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct TopicSummary {
    pub name: String,
    pub sample_count: usize,
    pub field_names: Vec<String>,
}
