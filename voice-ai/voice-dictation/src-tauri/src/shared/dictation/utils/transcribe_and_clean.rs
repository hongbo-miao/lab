use anyhow::Result;

use crate::shared::dictation::types::cleaned_speech::CleanedSpeech;
use crate::shared::dictation::types::dictation_models::DictationModels;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

pub fn transcribe_and_clean(
    models: &mut DictationModels,
    samples: &[f32],
    sample_rate: u32,
) -> Result<CleanedSpeech> {
    let spoken_text = transcribe_speech(&mut models.speech, samples, sample_rate)?;
    if spoken_text.is_empty() {
        return Ok(CleanedSpeech::default());
    }
    let text = models.cleaner.clean(&spoken_text).unwrap_or_else(|error| {
        eprintln!("Clean-up error: {error:#}");
        spoken_text.clone()
    });
    Ok(CleanedSpeech { text, spoken_text })
}
