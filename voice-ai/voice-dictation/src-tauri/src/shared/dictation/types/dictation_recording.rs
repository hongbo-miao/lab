use crate::shared::audio::types::recorder::Recording;
use crate::shared::dictation::types::cleaned_speech::CleanedSpeech;

pub struct DictationRecording {
    pub recording: Recording,
    /// The speech before `finished_count`, which was handled while recording.
    pub finished_speech: CleanedSpeech,
    pub finished_count: usize,
}
