use std::collections::HashMap;
use std::fs::File;

use anyhow::{Context, Result};
use candle_core::quantized::gguf_file::{Content, Value};
use candle_core::{DType, Device, Tensor};
use candle_nn::{Activation, VarBuilder};
use candle_transformers::models::qwen3::{Config, Model};

use crate::shared::clean_up::utils::get_weight_name::get_weight_name;

/// Also returns the token embeddings, which turn the model's output into tokens.
pub fn load_clean_up_model(
    content: &Content,
    file: &mut File,
    device: &Device,
) -> Result<(Model, Tensor)> {
    let get_value = |name: &str| -> Result<&Value> {
        content
            .metadata
            .get(&format!("qwen3.{name}"))
            .with_context(|| format!("The clean-up model has no {name}"))
    };
    let get_size = |name: &str| -> Result<usize> { Ok(get_value(name)?.to_u32()?.try_into()?) };

    let dtype = if device.is_cpu() {
        DType::F32
    } else {
        DType::F16
    };
    let mut weights = HashMap::new();
    for name in content.tensor_infos.keys() {
        let weight = content.tensor(file, name, device)?.dequantize(device)?;
        weights.insert(name.clone(), weight.to_dtype(dtype)?);
    }
    let embeddings = weights
        .get("token_embd.weight")
        .context("The clean-up model has no token embeddings")?
        .clone();

    let config = Config {
        vocab_size: embeddings.dim(0)?,
        hidden_size: get_size("embedding_length")?,
        intermediate_size: get_size("feed_forward_length")?,
        num_hidden_layers: get_size("block_count")?,
        num_attention_heads: get_size("attention.head_count")?,
        head_dim: get_size("attention.key_length")?,
        attention_bias: false,
        num_key_value_heads: get_size("attention.head_count_kv")?,
        max_position_embeddings: get_size("context_length")?,
        sliding_window: None,
        max_window_layers: 0,
        tie_word_embeddings: true,
        rope_theta: get_value("rope.freq_base")?.to_f32()?.into(),
        rms_norm_eps: get_value("attention.layer_norm_rms_epsilon")?
            .to_f32()?
            .into(),
        use_sliding_window: false,
        hidden_act: Activation::Silu,
    };
    let builder = VarBuilder::from_tensors(weights, dtype, device).rename_f(get_weight_name);
    Ok((Model::new(&config, builder)?, embeddings))
}
