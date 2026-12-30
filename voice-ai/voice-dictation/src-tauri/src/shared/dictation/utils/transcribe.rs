use std::time::Instant;

use anyhow::{Result, ensure};

use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::types::dictation_recording::DictationRecording;
use crate::shared::dictation::types::dictation_transcript::DictationTranscript;
use crate::shared::dictation::utils::transcribe_and_clean::transcribe_and_clean;

const MIN_AUDIO_SECONDS: f64 = 0.3;

pub fn transcribe(
    models: &mut DictationModels,
    dictation: DictationRecording,
) -> Result<DictationTranscript> {
    let samples = &dictation.recording.samples;
    let sample_rate = dictation.recording.sample_rate;
    let audio_seconds = samples.len() as f64 / f64::from(sample_rate);
    ensure!(
        audio_seconds >= MIN_AUDIO_SECONDS,
        "Hold the shortcut while you speak"
    );
    let started_at = Instant::now();
    let mut speech = dictation.finished_speech;
    speech.append(&transcribe_and_clean(
        models,
        &samples[dictation.finished_count..],
        sample_rate,
    )?);
    ensure!(!speech.spoken_text.is_empty(), "No speech was heard");
    Ok(DictationTranscript {
        text: speech.text,
        spoken_text: speech.spoken_text,
        audio_seconds,
        transcribe_seconds: started_at.elapsed().as_secs_f64(),
    })
}
