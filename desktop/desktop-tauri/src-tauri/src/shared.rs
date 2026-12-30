pub mod audio {
    pub mod types {
        pub mod live_resampler;
        pub mod recorder;
    }
    pub mod utils {
        pub mod get_level;
        pub mod mix_to_mono;
        pub mod resample;
    }
}
pub mod dictation {
    pub mod types {
        pub mod dictation_command;
        pub mod dictation_status;
        pub mod dictation_transcript;
    }
    pub mod utils {
        pub mod paste;
        pub mod record;
        pub mod run_dictation;
        pub mod set_status;
        pub mod transcribe;
    }
}
pub mod speech_model {
    pub mod constants {
        pub mod speech_model;
    }
    pub mod utils {
        pub mod download_speech_model;
        pub mod get_speech_model_path;
    }
}
pub mod tray {
    pub mod constants {
        pub mod tray_id;
    }
    pub mod utils {
        pub mod create_tray;
    }
}
pub mod window {
    pub mod constants {
        pub mod preview_window;
    }
    pub mod utils {
        pub mod create_preview;
        pub mod hide_preview;
        pub mod show_preview;
        pub mod show_window;
    }
}
