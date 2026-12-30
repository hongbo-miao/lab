use crate::shared::clean_up::types::cleaner::Cleaner;

/// Falls back to the spoken text when the clean-up fails.
pub fn clean(cleaner: &mut Cleaner, spoken_text: &str) -> String {
    if spoken_text.is_empty() {
        return String::new();
    }
    cleaner.clean(spoken_text).unwrap_or_else(|error| {
        eprintln!("Clean-up error: {error:#}");
        spoken_text.to_owned()
    })
}
