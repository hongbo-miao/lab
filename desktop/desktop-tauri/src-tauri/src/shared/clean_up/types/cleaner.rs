use std::fs::File;
use std::path::Path;

use anyhow::{Context, Error, Result, bail, ensure};
use candle_core::quantized::gguf_file::Content;
use candle_core::quantized::tokenizer::TokenizerFromGguf;
use candle_core::{Device, Tensor};
use candle_transformers::models::quantized_qwen3::ModelWeights;
use tokenizers::Tokenizer;

use crate::shared::clean_up::constants::clean_up_prompt::{
    CLEAN_UP_END_TOKEN, CLEAN_UP_PROMPT_END, CLEAN_UP_PROMPT_START,
};

const EXTRA_TOKENS: usize = 32;

/// Applies spoken corrections and removes filler words.
pub struct Cleaner {
    device: Device,
    model: ModelWeights,
    tokenizer: Tokenizer,
    end_token: u32,
}

impl Cleaner {
    pub fn load(path: &Path) -> Result<Self> {
        let device = if cfg!(target_os = "macos") {
            Device::new_metal(0)?
        } else {
            Device::Cpu
        };
        let mut file = File::open(path)?;
        let content = Content::read(&mut file)?;
        let tokenizer = Tokenizer::from_gguf(&content)?;
        let end_token = tokenizer
            .token_to_id(CLEAN_UP_END_TOKEN)
            .context("The clean-up model has no end token")?;
        let model = ModelWeights::from_gguf(content, &mut file, &device)?;
        let mut cleaner = Self {
            device,
            model,
            tokenizer,
            end_token,
        };
        // The first run is slow, because it prepares the GPU
        cleaner.clean("Hello.")?;
        Ok(cleaner)
    }

    pub fn clean(&mut self, text: &str) -> Result<String> {
        let max_tokens = self.encode(text)?.len() + EXTRA_TOKENS;
        let mut input = self.encode(&format!(
            "{CLEAN_UP_PROMPT_START}{text}{CLEAN_UP_PROMPT_END}"
        ))?;
        let mut output = Vec::new();
        let mut offset = 0;
        self.model.clear_kv_cache();
        while output.len() < max_tokens {
            let tokens = Tensor::new(input.as_slice(), &self.device)?.unsqueeze(0)?;
            let logits = self.model.forward(&tokens, offset)?.squeeze(0)?;
            let token = logits.argmax(0)?.to_scalar::<u32>()?;
            if token == self.end_token {
                let cleaned_text = self.tokenizer.decode(&output, true).map_err(Error::msg)?;
                let cleaned_text = cleaned_text.trim();
                ensure!(!cleaned_text.is_empty(), "Nothing was left");
                return Ok(cleaned_text.to_owned());
            }
            offset += input.len();
            output.push(token);
            input = vec![token];
        }
        bail!("The text became too long")
    }

    fn encode(&self, text: &str) -> Result<Vec<u32>> {
        let encoding = self.tokenizer.encode(text, false).map_err(Error::msg)?;
        Ok(encoding.get_ids().to_vec())
    }
}
