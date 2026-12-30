// usage: cu <model.gguf> <texts.txt, one per line> [rounds]
use std::{collections::HashMap, fs::File, time::Instant};
use anyhow::{Error, Result};
use candle_core::{D, DType, Device, Tensor, quantized::{gguf_file::Content, tokenizer::TokenizerFromGguf}};
use candle_nn::{Activation, VarBuilder};
use candle_transformers::models::{quantized_qwen3::ModelWeights, qwen3::{Config, Model}};
use tokenizers::Tokenizer;
include!("prompt.rs");

fn enc(t: &Tokenizer, s: &str) -> Vec<u32> { t.encode(s, false).map_err(Error::msg).unwrap().get_ids().to_vec() }

fn load(path: &str, dev: &Device, dtype: DType) -> Result<(Model, Tensor)> {
    let mut f = File::open(path)?;
    let c = Content::read(&mut f)?;
    let u = |k: &str| c.metadata[k].to_u32().unwrap() as usize;
    let cfg_vals = (u("qwen3.embedding_length"), u("qwen3.feed_forward_length"), u("qwen3.block_count"), u("qwen3.attention.head_count"), u("qwen3.attention.head_count_kv"), u("qwen3.attention.key_length"));
    let eps = c.metadata["qwen3.attention.layer_norm_rms_epsilon"].to_f32()? as f64;
    let theta = c.metadata["qwen3.rope.freq_base"].to_f32()? as f64;
    let mut m = HashMap::new();
    for name in c.tensor_infos.keys() {
        let t = c.tensor(&mut f, name, dev)?.dequantize(dev)?.to_dtype(dtype)?;
        let n = match name.as_str() {
            "token_embd.weight" => "model.embed_tokens.weight".into(),
            "output_norm.weight" => "model.norm.weight".into(),
            "output.weight" => "lm_head.weight".into(),
            _ => { let mut n = name.replacen("blk.", "model.layers.", 1);
              for (a, b) in [("attn_norm","input_layernorm"),("ffn_norm","post_attention_layernorm"),("attn_q_norm","self_attn.q_norm"),("attn_k_norm","self_attn.k_norm"),("attn_q.","self_attn.q_proj."),("attn_k.","self_attn.k_proj."),("attn_v.","self_attn.v_proj."),("attn_output","self_attn.o_proj"),("ffn_gate","mlp.gate_proj"),("ffn_up","mlp.up_proj"),("ffn_down","mlp.down_proj")] { n = n.replace(a, b); }
              n }
        };
        m.insert(n, t);
    }
    let head = m.get("lm_head.weight").unwrap_or(&m["model.embed_tokens.weight"]).t()?;
    let cfg = Config { vocab_size: head.dim(1)?, hidden_size: cfg_vals.0, intermediate_size: cfg_vals.1, num_hidden_layers: cfg_vals.2, num_attention_heads: cfg_vals.3, num_key_value_heads: cfg_vals.4, head_dim: cfg_vals.5, attention_bias: false, max_position_embeddings: 8192, sliding_window: None, max_window_layers: 0, tie_word_embeddings: true, rope_theta: theta, rms_norm_eps: eps, use_sliding_window: false, hidden_act: Activation::Silu };
    Ok((Model::new(&cfg, VarBuilder::from_tensors(m, dtype, dev))?, head))
}

fn now(dev: &Device, q: &mut ModelWeights, src_len: usize, input: &[u32], end: u32) -> Result<(Vec<u32>, usize)> {
    q.clear_kv_cache();
    let (mut input, mut out, mut off, mut n) = (input.to_vec(), vec![], 0, 0);
    while out.len() < src_len + 32 {
        let l = q.forward(&Tensor::new(input.as_slice(), dev)?.unsqueeze(0)?, off)?.squeeze(0)?;
        n += 1;
        let t = l.argmax(0)?.to_scalar::<u32>()?;
        if t == end { break; }
        off += input.len(); out.push(t); input = vec![t];
    }
    Ok((out, n))
}

/// The source tokens that follow the place where the output is now.
fn guess<'a>(src: &'a [u32], out: &[u32], place: &mut usize, k: usize) -> &'a [u32] {
    if !out.is_empty() {
        for n in [3, 2, 1] {
            if out.len() < n { continue; }
            let tail = &out[out.len() - n..];
            if let Some(i) = src[*place..].windows(n).position(|w| w == tail) { *place += i + n; let p = *place; *place = p.saturating_sub(n); return &src[p..(p + k).min(src.len())]; }
        }
        return &[];
    }
    &src[..k.min(src.len())]
}

fn spec(dev: &Device, base: &Model, head: &Tensor, pre: usize, src: &[u32], input: &[u32], end: u32, k: usize) -> Result<(Vec<u32>, usize)> {
    let mut cache = base.clone();
    let (mut off, mut pending, mut out, mut place, mut n) = (pre, input.to_vec(), vec![], 0, 0);
    loop {
        let g = guess(src, &out, &mut place, k);
        let mut inp = pending.clone(); inp.extend(g);
        let mut m = cache.clone();
        let h = m.forward(&Tensor::new(inp.as_slice(), dev)?.unsqueeze(0)?, off)?.squeeze(0)?;
        n += 1;
        let h = h.narrow(0, pending.len() - 1, g.len() + 1)?;
        let best = h.matmul(head)?.argmax(D::Minus1)?.to_vec1::<u32>()?;
        let ok = g.iter().zip(&best).take_while(|(a, b)| a == b).count();
        for &t in &best[..=ok] { if t == end || out.len() >= src.len() + 32 { return Ok((out, n)); } out.push(t); }
        if ok == g.len() { cache = m; off += inp.len(); pending = vec![best[ok]]; }
        else { pending.extend(&best[..=ok]); }
    }
}

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().collect();
    let rounds: usize = a.get(3).map_or(1, |s| s.parse().unwrap());
    let (dev, dtype) = if cfg!(target_os = "macos") { (Device::new_metal(0)?, DType::F16) } else { (Device::Cpu, DType::F32) };
    let mut f = File::open(&a[1])?;
    let c = Content::read(&mut f)?;
    let tok = Tokenizer::from_gguf(&c)?;
    let end = tok.token_to_id(CLEAN_UP_END_TOKEN).unwrap();
    let mut q = ModelWeights::from_gguf(c, &mut f, &dev)?;
    let t = Instant::now();
    let (mut base, head) = load(&a[1], &dev, dtype)?;
    println!("load full model {:?}", t.elapsed());
    let pre = enc(&tok, CLEAN_UP_PROMPT_START);
    base.forward(&Tensor::new(pre.as_slice(), &dev)?.unsqueeze(0)?, 0)?;
    for _ in 0..3 { now(&dev, &mut q, 40, &pre, end)?; spec(&dev, &base, &head, pre.len(), &pre[..40], &pre[..50], end, 16)?; }
    let texts = std::fs::read_to_string(&a[2])?;
    let ks = [0usize, 8, 16, 32, 64];
    let mut same = vec![0; ks.len()];
    let mut total = vec![0f64; ks.len() + 1];
    let mut count = 0;
    for text in texts.lines().filter(|l| !l.trim().is_empty()) {
        count += 1;
        let whole = enc(&tok, &format!("{CLEAN_UP_PROMPT_START}{text}{CLEAN_UP_PROMPT_END}"));
        let split_ok = whole.starts_with(&pre);
        let src = enc(&tok, text);
        let med = |v: &mut Vec<f64>| { v.sort_by(f64::total_cmp); v[v.len() / 2] };
        let mut v = vec![]; let mut r = (vec![], 0);
        for _ in 0..rounds { let t = Instant::now(); r = now(&dev, &mut q, src.len(), &whole, end)?; v.push(t.elapsed().as_secs_f64() * 1e3); }
        let m = med(&mut v); total[0] += m;
        let mut line = format!("{} tokens, prefix ok {split_ok}: now {m:.0} ms/{}", src.len(), r.1);
        let mut diff = String::new(); let mut seen = vec![r.0.clone()];
        for (i, &k) in ks.iter().enumerate() {
            let mut v = vec![]; let mut s = (vec![], 0);
            for _ in 0..rounds { let t = Instant::now(); s = spec(&dev, &base, &head, pre.len(), &src, &whole[pre.len()..], end, k)?; v.push(t.elapsed().as_secs_f64() * 1e3); }
            let m = med(&mut v); total[i + 1] += m;
            line += &format!(" | k{k} {m:.0}/{}", s.1);
            if s.0 == r.0 { same[i] += 1; } else if !seen.contains(&s.0) { seen.push(s.0.clone()); diff += &format!("\n   DIFF k{k}\n    now  {}\n    new  {}", tok.decode(&r.0, true).unwrap(), tok.decode(&s.0, true).unwrap()); }
        }
        println!("{line}{diff}");
    }
    println!("texts {count}; same as now per k {ks:?}: {same:?}; total ms now then per k: {total:.0?}");
    Ok(())
}
