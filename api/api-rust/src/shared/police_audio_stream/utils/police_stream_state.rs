use std::sync::{Arc, LazyLock};

use crate::shared::police_audio_stream::utils::police_audio_stream_manager::PoliceAudioStreamState;

pub static POLICE_STREAM_STATE: LazyLock<Arc<PoliceAudioStreamState>> =
    LazyLock::new(|| Arc::new(PoliceAudioStreamState::new()));
