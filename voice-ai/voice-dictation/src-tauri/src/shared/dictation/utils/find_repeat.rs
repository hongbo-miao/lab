use anyhow::Result;
use transcribe_cpp::Session;

use crate::shared::audio::constants::speech_sample_rate::SPEECH_SAMPLE_RATE;
use crate::shared::dictation::utils::transcribe_speech::transcribe_speech;

const MAX_TRIED_PAUSES: usize = 2;

/// Finds the pause before the last words, so that they can be heard again with the next part,
/// which helps to understand it. Returns the text before that pause, and the pause.
pub fn find_repeat<'a>(
    session: &mut Session,
    samples: &[f32],
    pauses: &[(usize, usize)],
    spoken_text: &'a str,
) -> Result<Option<(&'a str, usize)>> {
    let earlier_pauses = pauses
        .iter()
        .map(|(_, middle)| *middle)
        .filter(|middle| *middle < samples.len());
    for pause in earlier_pauses.rev().take(MAX_TRIED_PAUSES) {
        let last_text = transcribe_speech(session, &samples[pause..], SPEECH_SAMPLE_RATE)?;
        if !last_text.is_empty()
            && let Some(text) = spoken_text.strip_suffix(&last_text)
        {
            return Ok(Some((text.trim_end(), pause)));
        }
    }
    Ok(None)
}
