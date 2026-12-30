use std::fs::File;
use std::path::Path;

use anyhow::{Context, Error, Result, ensure};
use candle_core::quantized::gguf_file::Content;
use candle_core::quantized::tokenizer::TokenizerFromGguf;
use candle_core::{D, Device, Tensor};
use candle_transformers::models::qwen3::Model;
use tokenizers::Tokenizer;

use crate::shared::clean_up::constants::clean_up_prompt::{
    CLEAN_UP_END_TOKEN, CLEAN_UP_PROMPT_END, CLEAN_UP_PROMPT_START,
};
use crate::shared::clean_up::utils::guess_tokens::guess_tokens;
use crate::shared::clean_up::utils::load_clean_up_model::load_clean_up_model;

const EXTRA_TOKENS: usize = 32;

/// Applies spoken corrections and removes filler words.
pub struct Cleaner {
    device: Device,
    /// Has already read the start of the prompt
    model: Model,
    prompt_length: usize,
    embeddings: Tensor,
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
        let (model, embeddings) = load_clean_up_model(&content, &mut file, &device)?;
        let mut cleaner = Self {
            device,
            model,
            prompt_length: 0,
            embeddings: embeddings.t()?,
            tokenizer,
            end_token,
        };
        let prompt = cleaner.encode(CLEAN_UP_PROMPT_START)?;
        let input = Tensor::new(prompt.as_slice(), &cleaner.device)?.unsqueeze(0)?;
        cleaner.model.forward(&input, 0)?;
        cleaner.prompt_length = prompt.len();
        // The first run is slow, because it prepares the GPU
        cleaner.clean("Hello.")?;
        Ok(cleaner)
    }

    pub fn clean(&self, text: &str) -> Result<String> {
        let spoken = self.encode(text)?;
        let max_tokens = spoken.len() + EXTRA_TOKENS;
        let mut model = self.model.clone();
        let mut offset = self.prompt_length;
        let mut input = self.encode(&format!("{text}{CLEAN_UP_PROMPT_END}"))?;
        let mut cleaned = Vec::new();
        let mut place = 0;
        while !cleaned.ends_with(&[self.end_token]) {
            ensure!(cleaned.len() < max_tokens, "The text became too long");
            let guess = guess_tokens(&spoken, &cleaned, &mut place);
            let mut next_model = model.clone();
            let next = self.predict(&mut next_model, offset, &input, guess)?;
            // A wrong guess stays out of the model's memory
            if next.len() > guess.len() {
                model = next_model;
                offset += input.len() + guess.len();
                input.clear();
                input.extend(next.last());
            } else {
                input.extend(&next);
            }
            cleaned.extend(next);
        }
        let cleaned_text = self.tokenizer.decode(&cleaned, true).map_err(Error::msg)?;
        let cleaned_text = cleaned_text.trim();
        ensure!(!cleaned_text.is_empty(), "Nothing was left");
        Ok(cleaned_text.to_owned())
    }

    /// Returns the right part of the guess and the token after it.
    fn predict(
        &self,
        model: &mut Model,
        offset: usize,
        input: &[u32],
        guess: &[u32],
    ) -> Result<Vec<u32>> {
        let tokens = Tensor::new([input, guess].concat(), &self.device)?.unsqueeze(0)?;
        let mut tokens = model
            .forward(&tokens, offset)?
            .squeeze(0)?
            .narrow(0, input.len() - 1, guess.len() + 1)?
            .matmul(&self.embeddings)?
            .argmax(D::Minus1)?
            .to_vec1::<u32>()?;
        let right_count = guess
            .iter()
            .zip(&tokens)
            .take_while(|(guessed, token)| guessed == token)
            .count();
        tokens.truncate(right_count + 1);
        Ok(tokens)
    }

    fn encode(&self, text: &str) -> Result<Vec<u32>> {
        let encoding = self.tokenizer.encode(text, false).map_err(Error::msg)?;
        Ok(encoding.get_ids().to_vec())
    }
}

#[cfg(test)]
#[path = "tmp_clean_test.rs"]
mod tests;
