use std::time::Instant;

use anyhow::{Result, ensure};
use transcribe_cpp::{RunOptions, Session};

use crate::shared::audio::types::recorder::Recording;
use crate::shared::audio::utils::resample::resample;
use crate::shared::dictation::types::dictation_transcript::DictationTranscript;
use crate::shared::speech_model::constants::speech_model::SPEECH_MODEL_SAMPLE_RATE;

const MIN_AUDIO_SECONDS: f64 = 0.3;

pub fn transcribe(session: &mut Session, recording: &Recording) -> Result<DictationTranscript> {
    let audio_seconds = recording.samples.len() as f64 / f64::from(recording.sample_rate);
    ensure!(
        audio_seconds >= MIN_AUDIO_SECONDS,
        "Hold the shortcut while you speak"
    );
    let started_at = Instant::now();
    let samples = resample(
        &recording.samples,
        recording.sample_rate,
        SPEECH_MODEL_SAMPLE_RATE,
    )?;
    let text = session
        .run(&samples, &RunOptions::default())?
        .text
        .trim()
        .to_owned();
    ensure!(!text.is_empty(), "No speech was heard");
    Ok(DictationTranscript {
        text,
        audio_seconds,
        transcribe_seconds: started_at.elapsed().as_secs_f64(),
    })
}
