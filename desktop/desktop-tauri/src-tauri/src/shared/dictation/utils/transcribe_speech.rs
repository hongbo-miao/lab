use anyhow::Result;
use transcribe_cpp::{RunOptions, Session};

use crate::shared::audio::constants::speech_sample_rate::SPEECH_SAMPLE_RATE;
use crate::shared::audio::utils::resample::resample;

pub fn transcribe_speech(
    session: &mut Session,
    samples: &[f32],
    sample_rate: u32,
) -> Result<String> {
    let samples = resample(samples, sample_rate, SPEECH_SAMPLE_RATE)?;
    let transcript = session.run(&samples, &RunOptions::default())?;
    Ok(transcript.text.trim().to_owned())
}
