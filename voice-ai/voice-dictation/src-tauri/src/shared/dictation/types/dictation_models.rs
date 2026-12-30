use anyhow::Result;
use tauri::AppHandle;
use transcribe_cpp::{Model, Session, VadSession};

use crate::shared::clean_up::types::cleaner::Cleaner;
use crate::shared::model::constants::clean_up_model::CLEAN_UP_MODEL;
use crate::shared::model::constants::speech_model::SPEECH_MODEL;
use crate::shared::model::constants::voice_detection_model::VOICE_DETECTION_MODEL;
use crate::shared::model::utils::get_model_path::get_model_path;

pub struct DictationModels {
    pub speech: Session,
    pub voice_detection: VadSession,
    pub cleaner: Cleaner,
}

impl DictationModels {
    pub fn load(app: &AppHandle) -> Result<Self> {
        Ok(Self {
            speech: Model::load(get_model_path(app, &SPEECH_MODEL)?)?.session()?,
            voice_detection: Model::load(get_model_path(app, &VOICE_DETECTION_MODEL)?)?
                .vad_session()?,
            cleaner: Cleaner::load(&get_model_path(app, &CLEAN_UP_MODEL)?)?,
        })
    }
}
