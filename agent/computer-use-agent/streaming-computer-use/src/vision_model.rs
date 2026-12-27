use std::collections::HashMap;
use std::iter;
use std::path::Path;
use std::rc::Rc;
use std::time::Instant;

use anyhow::{Context, Result, ensure};
use image::RgbImage;
use pmetal_cache::kv_cache::KVCache;
use pmetal_data::Tokenizer;
use pmetal_data::qwen_vl_processing::{ProcessedMedia, QwenVlProcessor};
use pmetal_models::DynamicModel;
use pmetal_models::architectures::qwen3::Qwen3ForCausalLM;
use pmetal_models::architectures::qwen3_5_vision::{
    EncodedMedia, MropePositions, Qwen3_5MultimodalConfig, Qwen3_5VisionModel, load_visual_tensors,
    rope_index,
};
use pmetal_models::dispatcher::DynamicModelLoadOptions;
use pmetal_runtime::CompiledFn;
use pmetal_runtime::compat::{Array, ops};

use crate::board::{PART_PICTURE, SCREEN_PICTURE};
use crate::question::{Answer, Question};

const CONTEXT_SIZE: usize = 4096;
/// A position has a time, a row and a column
const POSITION_AXES: usize = 3;

pub struct VisionModel {
    model: DynamicModel,
    vision: Vision,
    tokenizer: Tokenizer,
    cache: KVCache,
    instructions: String,
    instruction_tokens: Vec<u32>,
}

impl VisionModel {
    pub fn new(directory: &Path) -> Result<Self> {
        let model = DynamicModel::load_with_options(
            directory,
            DynamicModelLoadOptions {
                // Without this, the 4-bit model is unpacked and writes almost three times slower
                keep_quantized: true,
                ..DynamicModelLoadOptions::default()
            },
        )?;
        let tokenizer = Tokenizer::from_model_dir(directory)?;
        let cache = model.create_cache(CONTEXT_SIZE);
        Ok(Self {
            model,
            vision: Vision::load(directory)?,
            tokenizer,
            cache,
            instructions: String::new(),
            instruction_tokens: vec![],
        })
    }

    /// Read the instructions once, so that every answer can reuse them.
    pub fn read_instructions(&mut self, instructions: &str) -> Result<()> {
        instructions.clone_into(&mut self.instructions);
        self.instruction_tokens = self.tokenizer.encode(instructions)?;
        self.cache.reset();
        let model = to_qwen3(&mut self.model)?;
        let embeddings = model.embed_tokens(&to_token_array(&self.instruction_tokens)?)?;
        model
            .forward_embeddings_last(&embeddings, None, Some(&mut self.cache), None)?
            .try_eval()?;
        Ok(())
    }

    /// `is_finished` gets the unfinished answer after every step, and can end it.
    pub fn answer(
        &mut self,
        image: &RgbImage,
        question: &Question,
        mut is_finished: impl FnMut(&str) -> Result<bool>,
    ) -> Result<Answer> {
        let look_started_at = Instant::now();
        let picture = self.vision.processor.preprocess_image(image)?;
        let picture_token_count = picture.num_tokens(self.vision.config.vision.spatial_merge_size);
        let prompt = format!(
            "{}<|vision_start|><|image_pad|><|vision_end|>{}<|im_end|>\n<|im_start|>assistant\n{}",
            self.instructions, question.after_picture, question.answer_start
        );
        let mut guess_tokens = match question.guess {
            Some(guess) => self.tokenizer.encode(&guess(""))?,
            None => vec![],
        };
        let mut tokens = self
            .tokenizer
            .encode(&prompt)?
            .into_iter()
            .flat_map(|token| {
                let is_picture = token == self.vision.config.image_token_id;
                iter::repeat_n(token, if is_picture { picture_token_count } else { 1 })
            })
            .collect::<Vec<_>>();
        let instruction_count = self.instruction_tokens.len();
        ensure!(
            tokens.starts_with(&self.instruction_tokens),
            "the prompt does not start with the instructions"
        );
        tokens.extend(&guess_tokens);
        let encoded = self.vision.look(&tokens, &picture)?;
        let look = look_started_at.elapsed();

        let read_started_at = Instant::now();
        // Forget the last picture and answer, and keep the instructions
        let old_token_count = self.cache.seq_len() - instruction_count;
        ensure!(
            self.cache.rollback(old_token_count) == old_token_count,
            "the prompt cache cannot go back to the instructions"
        );
        let model = to_qwen3(&mut self.model)?;
        let new_tokens = &tokens[instruction_count..];
        let text_embeddings = model.embed_tokens(&to_token_array(new_tokens)?)?;
        let picture_details =
            encoded.scatter_deepstack(new_tokens, &self.vision.config, text_embeddings.dtype())?;
        let picked = pick_tokens(
            model,
            &encoded.merge(&text_embeddings, new_tokens, &self.vision.config)?,
            &positions_from(&encoded.positions, instruction_count)?,
            &mut self.cache,
            picture_details
                .as_ref()
                .map(|(mask, features)| (mask, features.as_slice())),
            1 + guess_tokens.len(),
        )?;
        picked.try_eval()?;
        let read = read_started_at.elapsed();

        let write_started_at = Instant::now();
        let mut text = String::new();
        let mut token_count = 0;
        let mut position = encoded.positions.next_position;
        if let Some(guess) = question.guess {
            let mut picked_tokens = to_tokens(&picked)?;
            'writing: loop {
                let right_count = guess_tokens
                    .iter()
                    .zip(&picked_tokens)
                    .take_while(|(guessed, picked)| guessed == picked)
                    .count();
                // The check also gives the token that follows the right part of the guess
                for token in &picked_tokens[..=right_count] {
                    text += &self.tokenizer.decode(&[*token])?;
                    token_count += 1;
                    if is_finished(&text)? || token_count >= question.max_answer_tokens {
                        break 'writing;
                    }
                }
                let wrong_count = guess_tokens.len() - right_count;
                ensure!(
                    self.cache.rollback(wrong_count) == wrong_count,
                    "the wrong part of the guess cannot be forgotten"
                );
                position -= i32::try_from(wrong_count)?;

                guess_tokens = self.tokenizer.encode(&guess(&text))?;
                let mut new_tokens = vec![picked_tokens[right_count]];
                new_tokens.extend(&guess_tokens);
                let next_position = position + i32::try_from(new_tokens.len())?;
                let positions: Vec<_> = (position..next_position).collect();
                position = next_position;
                let embeddings = model.embed_tokens(&to_token_array(&new_tokens)?)?;
                picked_tokens = to_tokens(&pick_tokens(
                    model,
                    &embeddings,
                    &Array::from_i32_slice(&positions),
                    &mut self.cache,
                    None,
                    new_tokens.len(),
                )?)?;
            }
            return Ok(Answer {
                text,
                look,
                read,
                write: write_started_at.elapsed(),
            });
        }
        let mut token = picked;
        let mut read_next = |tokens: &Array| -> Result<Array> {
            let next_position = position + tokens.dim(1);
            let positions: Vec<_> = (position..next_position).collect();
            position = next_position;
            let embeddings = model.embed_tokens(tokens)?;
            let next_token = pick_tokens(
                model,
                &embeddings,
                &Array::from_i32_slice(&positions),
                &mut self.cache,
                None,
                1,
            )?;
            ops::async_eval([&next_token]);
            Ok(next_token)
        };
        while token_count < question.max_answer_tokens {
            // Without skipping, the GPU can start on the next token before this one is known
            let early_token = if question.certain_text.is_some() {
                None
            } else {
                Some(read_next(&token)?)
            };
            let mut new_tokens = vec![token.item_u32()];
            token_count += 1;
            text += &self.tokenizer.decode(&new_tokens)?;
            if let Some(certain_text) = question.certain_text {
                // The model reads this together with its last token, instead of writing it step by step
                let certain = certain_text(&text);
                if !certain.is_empty() {
                    new_tokens.extend(self.tokenizer.encode(certain)?);
                    text += certain;
                }
            }
            if is_finished(&text)? {
                break;
            }
            token = match early_token {
                Some(token) => token,
                None => read_next(&to_token_array(&new_tokens)?)?,
            };
        }
        Ok(Answer {
            text,
            look,
            read,
            write: write_started_at.elapsed(),
        })
    }
}

fn to_qwen3(model: &mut DynamicModel) -> Result<&mut Qwen3ForCausalLM> {
    model.as_qwen3_mut().context("this is not a Qwen3 model")
}

struct Vision {
    config: Qwen3_5MultimodalConfig,
    processor: QwenVlProcessor,
    /// One for every size of picture, by its number of patches in time, height and width
    merged_towers: HashMap<[usize; 3], CompiledFn>,
}

impl Vision {
    fn load(directory: &Path) -> Result<Self> {
        let config = Qwen3_5MultimodalConfig::from_model_dir(directory)?;
        let mut processor = QwenVlProcessor::from_model_dir(directory)?;
        // The pictures already have the right size, and it would enlarge small ones to 256 x 256
        processor.image.do_resize = false;

        let mut weights = load_visual_tensors(directory)?;
        for (name, weight) in &mut weights {
            // MLX model files keep the colors last here, and PMetal expects them first and flattened
            if name.ends_with("patch_embed.proj.weight") && weight.ndim() == 5 {
                *weight = weight
                    .transpose_axes(&[0, 4, 1, 2, 3])
                    .reshape(&[weight.dim(0), config.vision.patch_dim().try_into()?]);
            }
        }
        let mut tower = Qwen3_5VisionModel::new(config.vision.clone())?;
        tower.load_weights(weights)?;

        // PMetal runs the many small GPU steps one by one. Merging them makes looking much faster.
        let tower = Rc::new(tower);
        let output_count = 1 + config.vision.deepstack_visual_indexes.len();
        let mut merged_towers = HashMap::new();
        for (width, height) in [SCREEN_PICTURE, PART_PICTURE] {
            let grid = processor
                .preprocess_image(&RgbImage::new(width, height))?
                .grid_thw;
            let tower = Rc::clone(&tower);
            let merged_tower = CompiledFn::new(output_count, false, move |inputs| {
                let (features, details) = tower
                    .forward_with_deepstack(&inputs[0], &[grid])
                    .expect("the picture has the size that the tower was prepared for");
                iter::once(features).chain(details).collect()
            })?;
            merged_towers.insert(grid, merged_tower);
        }
        Ok(Self {
            config,
            processor,
            merged_towers,
        })
    }

    fn look(&mut self, tokens: &[u32], picture: &ProcessedMedia) -> Result<EncodedMedia> {
        let merged_tower = self
            .merged_towers
            .get_mut(&picture.grid_thw)
            .context("the tower was not prepared for this size of picture")?;
        let patches = Array::from_f32_slice(
            &picture.pixel_values,
            &[
                picture.num_patches().try_into()?,
                self.config.vision.patch_dim().try_into()?,
            ],
        );
        let mut outputs = merged_tower.call(&[&patches])?.into_iter();
        let features = outputs.next().context("the tower returned nothing")?;
        // This runs the whole tower
        features.try_eval()?;
        Ok(EncodedMedia {
            image_features: Some(features),
            video_features: None,
            deepstack_features: outputs.map(|details| vec![details]).collect(),
            positions: rope_index(
                tokens,
                &[picture.grid_thw],
                &[],
                self.config.vision.spatial_merge_size,
                self.config.image_token_id,
                self.config.video_token_id,
            )?,
        })
    }
}

fn to_token_array(tokens: &[u32]) -> Result<Array> {
    Ok(Array::from_u32_slice(
        tokens,
        &[1, tokens.len().try_into()?],
    ))
}

fn positions_from(positions: &MropePositions, start: usize) -> Result<Array> {
    let values: Vec<i32> = positions
        .positions
        .chunks(positions.len)
        .flat_map(|axis| &axis[start..])
        .copied()
        .collect();
    let shape = [
        POSITION_AXES.try_into()?,
        (positions.len - start).try_into()?,
    ];
    Ok(Array::from_i32_slice_shaped(&values, &shape))
}

/// What the model writes after each of the last `count` tokens.
fn pick_tokens(
    model: &mut Qwen3ForCausalLM,
    embeddings: &Array,
    positions: &Array,
    cache: &mut KVCache,
    picture_details: Option<(&Array, &[Array])>,
    count: usize,
) -> Result<Array> {
    let hidden = model.model.forward_embeddings_with_capture(
        embeddings.clone(),
        None,
        Some(cache),
        Some(positions),
        None,
        picture_details,
    )?;
    let count = i32::try_from(count)?;
    let end = hidden.dim(1);
    let last = hidden.slice(&[0, end - count, 0], &[1, end, hidden.dim(2)]);
    // The model writes with the same table that it reads with
    let logits = model.model.embed_tokens.as_linear(&last);
    Ok(ops::argmax_axis(&logits, -1).reshape(&[1, count]))
}

fn to_tokens(picked: &Array) -> Result<Vec<u32>> {
    picked.try_eval()?;
    Ok(picked.as_slice::<u32>().to_vec())
}
