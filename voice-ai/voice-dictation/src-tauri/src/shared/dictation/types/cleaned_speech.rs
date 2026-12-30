use crate::shared::dictation::utils::join_text::join_text;

#[derive(Default)]
pub struct CleanedSpeech {
    pub text: String,
    pub spoken_text: String,
}

impl CleanedSpeech {
    pub fn append(&mut self, speech: &Self) {
        self.text = join_text(&self.text, &speech.text);
        self.spoken_text = join_text(&self.spoken_text, &speech.spoken_text);
    }
}
