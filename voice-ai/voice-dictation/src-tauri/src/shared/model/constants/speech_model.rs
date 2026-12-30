use crate::shared::model::types::model_file::ModelFile;

// https://huggingface.co/handy-computer/cohere-transcribe-2.0-gguf
pub const SPEECH_MODEL: ModelFile = ModelFile {
    name: "cohere-transcribe-2.0-Q4_K_M.gguf",
    url: "https://huggingface.co/handy-computer/cohere-transcribe-2.0-gguf/resolve/c5ee570b152bafdede71a08da15a10526d889209/cohere-transcribe-2.0-Q4_K_M.gguf",
    sha256: "27ce7f9d9a69bf00353e8d69a17a4a79f070fad993a3e836ab76514589da8890",
    bytes: 1_404_711_296,
};
