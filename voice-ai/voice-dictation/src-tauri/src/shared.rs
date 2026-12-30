pub mod audio {
    pub mod constants {
        pub mod speech_sample_rate;
    }
    pub mod types {
        pub mod recorder;
    }
    pub mod utils {
        pub mod get_level;
        pub mod mix_to_mono;
        pub mod resample;
    }
}
pub mod clean_up {
    pub mod constants {
        pub mod clean_up_prompt;
    }
    pub mod types {
        pub mod cleaner;
    }
    pub mod utils {
        pub mod get_weight_name;
        pub mod guess_tokens;
        pub mod load_clean_up_model;
    }
}
pub mod dictation {
    pub mod types {
        pub mod dictation_command;
        pub mod dictation_models;
        pub mod dictation_recording;
        pub mod dictation_status;
        pub mod dictation_transcript;
        pub mod finished_speech;
    }
    pub mod utils {
        pub mod clean;
        pub mod find_pauses;
        pub mod find_repeat;
        pub mod finish_part;
        pub mod get_agreed_text;
        pub mod join_text;
        pub mod paste;
        pub mod record;
        pub mod run_dictation;
        pub mod set_status;
        pub mod split_last_sentence;
        pub mod strip_last_words;
        pub mod transcribe;
        pub mod transcribe_speech;
    }
}
pub mod model {
    pub mod constants {
        pub mod clean_up_model;
        pub mod speech_model;
        pub mod voice_detection_model;
    }
    pub mod types {
        pub mod model_file;
    }
    pub mod utils {
        pub mod download_missing_models;
        pub mod download_model;
        pub mod get_missing_models;
        pub mod get_model_path;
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
