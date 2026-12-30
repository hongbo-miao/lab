use anyhow::Result;
use tauri::AppHandle;
use transcribe_cpp::{Model, Session};

use crate::shared::clean_up::types::cleaner::Cleaner;
use crate::shared::model::constants::clean_up_model::CLEAN_UP_MODEL;
use crate::shared::model::constants::preview_model::PREVIEW_MODEL;
use crate::shared::model::constants::speech_model::SPEECH_MODEL;
use crate::shared::model::utils::get_model_path::get_model_path;

pub struct DictationModels {
    pub preview: Session,
    pub speech: Session,
    pub cleaner: Cleaner,
}

impl DictationModels {
    pub fn load(app: &AppHandle) -> Result<Self> {
        Ok(Self {
            preview: Model::load(get_model_path(app, &PREVIEW_MODEL)?)?.session()?,
            speech: Model::load(get_model_path(app, &SPEECH_MODEL)?)?.session()?,
            cleaner: Cleaner::load(&get_model_path(app, &CLEAN_UP_MODEL)?)?,
        })
    }
}
