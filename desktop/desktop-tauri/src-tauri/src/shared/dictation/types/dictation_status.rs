use serde::Serialize;

#[derive(Clone, Debug, Serialize)]
#[serde(rename_all = "camelCase", tag = "kind")]
pub enum DictationStatus {
    NeedsModels { bytes: u64, error: Option<String> },
    Downloading { progress: f64 },
    Loading,
    Ready { error: Option<String> },
    Recording { level: f32, text: String },
    Transcribing { text: String },
}
