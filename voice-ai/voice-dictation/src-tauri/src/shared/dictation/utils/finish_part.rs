use anyhow::Result;
use transcribe_cpp::VadOptions;

use crate::shared::audio::constants::speech_sample_rate::SPEECH_SAMPLE_RATE;
use crate::shared::audio::utils::resample::resample;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::types::finished_speech::FinishedSpeech;
use crate::shared::dictation::utils::find_pause::find_pause;
use crate::shared::dictation::utils::join_text::join_text;
use crate::shared::dictation::utils::split_last_sentence::split_last_sentence;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

const MIN_PART_SECONDS: usize = 20;
const MARGIN_SECONDS: usize = 5;
const MIN_PAUSE_MILLISECONDS: i32 = 200;

/// Handles the speech up to a pause once there is enough of it, and returns whether it did.
pub fn finish_part(
    models: &mut DictationModels,
    samples: &[f32],
    sample_rate: u32,
    speech: &mut FinishedSpeech,
) -> Result<bool> {
    if samples.len() < sample_rate as usize * MIN_PART_SECONDS {
        return Ok(false);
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
        return Ok(false);
    };
    let count = pause * sample_rate as usize / SPEECH_SAMPLE_RATE as usize;
    let spoken_text = transcribe_speech(&mut models.speech, &samples[..count], sample_rate)?;
    speech.add_spoken_text(&spoken_text);
    speech.sample_count += count;

    let (start, last_sentence) = split_last_sentence(&speech.waiting_text);
    // When the last sentence corrects the text before it, both wait for the next part
    if !start.is_empty()
        && let Ok(cleaned_start) = models.cleaner.clean(start)
        && let Ok(cleaned_text) = models.cleaner.clean(&speech.waiting_text)
        && cleaned_text.starts_with(&cleaned_start)
    {
        speech.text = join_text(&speech.text, &cleaned_start);
        speech.waiting_text = last_sentence.to_owned();
    }
    Ok(true)
}
