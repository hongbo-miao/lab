use anyhow::Result;
use transcribe_cpp::Session;

use crate::shared::audio::constants::speech_sample_rate::SPEECH_SAMPLE_RATE;
use crate::shared::dictation::utils::strip_last_words::strip_last_words;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

const MAX_TRIED_PAUSES: usize = 2;
const MAX_REPEAT_SECONDS: usize = 10;

/// Finds the pause before the last words, so that they can be heard again with the next part,
/// which helps to understand it. Returns the text before that pause, and the pause.
pub fn find_repeat<'a>(
    session: &mut Session,
    samples: &[f32],
    pauses: &[(usize, usize)],
    spoken_text: &'a str,
) -> Result<Option<(&'a str, usize)>> {
    let min_pause = samples
        .len()
        .saturating_sub(SPEECH_SAMPLE_RATE as usize * MAX_REPEAT_SECONDS);
    let earlier_pauses = pauses
        .iter()
        .map(|(_, middle)| *middle)
        .filter(|middle| (min_pause..samples.len()).contains(middle));
    for pause in earlier_pauses.rev().take(MAX_TRIED_PAUSES) {
        let last_text = transcribe_speech(session, &samples[pause..], SPEECH_SAMPLE_RATE)?;
        if let Some(text) = strip_last_words(spoken_text, &last_text) {
            return Ok(Some((text, pause)));
        }
    }
    Ok(None)
}
