use std::sync::{Arc, LazyLock};

use crate::shared::emergency_audio_stream::utils::emergency_audio_stream_manager::FireAudioStreamState;

pub static EMERGENCY_STREAM_STATE: LazyLock<Arc<FireAudioStreamState>> =
    LazyLock::new(|| Arc::new(FireAudioStreamState::new()));
