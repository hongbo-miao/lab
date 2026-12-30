use crate::shared::audio::types::recorder::Recording;
use crate::shared::dictation::types::finished_speech::FinishedSpeech;

pub struct DictationRecording {
    pub recording: Recording,
    pub finished_speech: FinishedSpeech,
}
