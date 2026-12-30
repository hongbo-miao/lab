use anyhow::Result;
use transcribe_cpp::VadOptions;

use crate::shared::audio::constants::speech_sample_rate::SPEECH_SAMPLE_RATE;
use crate::shared::audio::utils::resample::resample;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::types::finished_speech::FinishedSpeech;
use crate::shared::dictation::utils::find_pauses::find_pauses;
use crate::shared::dictation::utils::find_repeat::find_repeat;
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
    let pauses = find_pauses(&segments, speech_samples.len(), margin);
    let Some(&(_, end)) = pauses.iter().max_by_key(|(length, _)| *length) else {
        return Ok(false);
    };
    let spoken_text = transcribe_speech(
        &mut models.speech,
        &speech_samples[..end],
        SPEECH_SAMPLE_RATE,
    )?;
    let repeat = find_repeat(
        &mut models.speech,
        &speech_samples[..end],
        &pauses,
        &spoken_text,
    )?;
    let (finished_text, finished_end) = repeat.unwrap_or((&spoken_text, end));
    let waiting_text = join_text(&speech.waiting_text, &spoken_text);
    speech.add_spoken_text(finished_text);
    speech.sample_count += finished_end * sample_rate as usize / SPEECH_SAMPLE_RATE as usize;

    let (start, last_sentence) = if repeat.is_some() {
        (speech.waiting_text.as_str(), "")
    } else {
        split_last_sentence(&speech.waiting_text)
    };
    // When the last sentence corrects the text before it, both wait for the next part
    if !start.is_empty()
        && let Ok(cleaned_start) = models.cleaner.clean(start)
        && let Ok(cleaned_text) = models.cleaner.clean(&waiting_text)
        && cleaned_text.starts_with(&cleaned_start)
    {
        speech.text = join_text(&speech.text, &cleaned_start);
        speech.waiting_text = last_sentence.to_owned();
    }
    Ok(true)
}
