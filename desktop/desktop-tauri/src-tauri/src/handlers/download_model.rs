use std::sync::mpsc::Sender;

use tauri::State;

use crate::shared::dictation::types::dictation_command::DictationCommand;

#[tauri::command]
pub fn download_model(commands: State<Sender<DictationCommand>>) -> Result<(), String> {
    commands
        .send(DictationCommand::DownloadModel)
        .map_err(|error| error.to_string())
}
