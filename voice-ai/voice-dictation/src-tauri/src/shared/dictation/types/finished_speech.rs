use crate::shared::dictation::utils::join_text::join_text;

/// The speech that was handled while recording.
#[derive(Default)]
pub struct FinishedSpeech {
    pub text: String,
    /// Transcribed but not cleaned yet, because the next words can still correct it.
    pub waiting_text: String,
    pub spoken_text: String,
    pub sample_count: usize,
    /// The seconds after `sample_count` that were transcribed and are only heard again.
    pub repeated_seconds: f64,
}

impl FinishedSpeech {
    pub fn add_spoken_text(&mut self, spoken_text: &str) {
        self.waiting_text = join_text(&self.waiting_text, spoken_text);
        self.spoken_text = join_text(&self.spoken_text, spoken_text);
    }
}
