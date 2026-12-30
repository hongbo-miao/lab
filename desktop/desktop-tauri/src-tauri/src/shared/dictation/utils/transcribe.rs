use std::time::Instant;

use anyhow::{Result, ensure};

use crate::shared::audio::types::recorder::Recording;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::types::dictation_transcript::DictationTranscript;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

const MIN_AUDIO_SECONDS: f64 = 0.3;

pub fn transcribe(
    models: &mut DictationModels,
    recording: &Recording,
) -> Result<DictationTranscript> {
    let audio_seconds = recording.samples.len() as f64 / f64::from(recording.sample_rate);
    ensure!(
        audio_seconds >= MIN_AUDIO_SECONDS,
        "Hold the shortcut while you speak"
    );
    let started_at = Instant::now();
    let spoken_text = transcribe_speech(
        &mut models.speech,
        &recording.samples,
        recording.sample_rate,
    )?;
    ensure!(!spoken_text.is_empty(), "No speech was heard");
    let text = models.cleaner.clean(&spoken_text).unwrap_or_else(|error| {
        eprintln!("Clean-up error: {error:#}");
        spoken_text.clone()
    });
    Ok(DictationTranscript {
        text,
        spoken_text,
        audio_seconds,
        transcribe_seconds: started_at.elapsed().as_secs_f64(),
    })
}
