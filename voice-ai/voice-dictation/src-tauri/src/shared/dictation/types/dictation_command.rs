use std::time::Instant;

pub enum DictationCommand {
    DownloadModels,
    PressShortcut(Instant),
    ReleaseShortcut(Instant),
}
