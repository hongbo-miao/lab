const LAYER_WEIGHT_NAMES: [(&str, &str); 12] = [
    ("model.layers.", "blk."),
    ("input_layernorm", "attn_norm"),
    ("post_attention_layernorm", "ffn_norm"),
    ("self_attn.q_norm", "attn_q_norm"),
    ("self_attn.k_norm", "attn_k_norm"),
    ("self_attn.q_proj", "attn_q"),
    ("self_attn.k_proj", "attn_k"),
    ("self_attn.v_proj", "attn_v"),
    ("self_attn.o_proj", "attn_output"),
    ("mlp.gate_proj", "ffn_gate"),
    ("mlp.up_proj", "ffn_up"),
    ("mlp.down_proj", "ffn_down"),
];

/// Turns a name from Candle's Qwen3 model into the name in a GGUF file.
pub fn get_weight_name(name: &str) -> String {
    match name {
        "model.embed_tokens.weight" => "token_embd.weight".to_owned(),
        "model.norm.weight" => "output_norm.weight".to_owned(),
        _ => LAYER_WEIGHT_NAMES
            .iter()
            .fold(name.to_owned(), |name, (from, to)| name.replace(from, to)),
    }
}

#[cfg(test)]
#[path = "get_weight_name_test.rs"]
mod tests;
