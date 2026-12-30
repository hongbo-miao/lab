use anyhow::Result;
use transcribe_cpp::VadOptions;

use crate::shared::audio::constants::speech_sample_rate::SPEECH_SAMPLE_RATE;
use crate::shared::audio::utils::resample::resample;
use crate::shared::dictation::types::cleaned_speech::CleanedSpeech;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::utils::find_pause::find_pause;
use crate::shared::dictation::utils::transcribe_and_clean::transcribe_and_clean;

const MIN_PART_SECONDS: usize = 20;
const MARGIN_SECONDS: usize = 5;
const MIN_PAUSE_MILLISECONDS: i32 = 200;

/// Handles the speech up to a pause once there is enough of it, and returns it with its sample count.
pub fn finish_part(
    models: &mut DictationModels,
    samples: &[f32],
    sample_rate: u32,
) -> Result<Option<(CleanedSpeech, usize)>> {
    if samples.len() < sample_rate as usize * MIN_PART_SECONDS {
        return Ok(None);
    }
    let speech_samples = resample(samples, sample_rate, SPEECH_SAMPLE_RATE)?;
    let options = VadOptions {
        min_silence_ms: MIN_PAUSE_MILLISECONDS,
        ..VadOptions::default()
    };
    let segments = models
        .voice_detection
        .run(&speech_samples, &options)?
        .segments;
    let margin = SPEECH_SAMPLE_RATE as usize * MARGIN_SECONDS;
    let Some(pause) = find_pause(&segments, speech_samples.len(), margin) else {
        return Ok(None);
    };
    let count = pause * sample_rate as usize / SPEECH_SAMPLE_RATE as usize;
    let speech = transcribe_and_clean(models, &samples[..count], sample_rate)?;
    Ok(Some((speech, count)))
}
