use serde::Serialize;

#[derive(Clone, Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DictationTranscript {
    pub text: String,
    pub spoken_text: String,
    pub audio_seconds: f64,
    pub transcribe_seconds: f64,
}
