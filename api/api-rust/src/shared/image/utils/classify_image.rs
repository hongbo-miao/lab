use std::io::Read;
use std::sync::{LazyLock, Mutex};

use ort::session::Session;

use crate::shared::image::utils::load_labels::load_labels;
use crate::shared::image::utils::load_model::load_model;
use crate::shared::image::utils::process_image::process_image;

static SESSION: LazyLock<Result<Mutex<Session>, String>> =
    LazyLock::new(|| load_model().map(Mutex::new));

pub fn classify_image(mut image: impl Read) -> Result<(String, f64), String> {
    // Get image data from upload
    let mut image_data = Vec::new();
    image
        .read_to_end(&mut image_data)
        .map_err(|error| error.to_string())?;

    // Process image
    let image_data_processed = process_image(&image_data)?;

    // Run inference
    let mut session = SESSION
        .as_ref()
        .map_err(String::clone)?
        .lock()
        .map_err(|error| format!("Failed to lock model session: {}", error))?;

    // Create input tensor for ONNX Runtime
    let input_tensor =
        ort::value::Tensor::from_array((vec![1usize, 3, 224, 224], image_data_processed))
            .map_err(|error| format!("Failed to create ONNX tensor: {}", error))?;

    let outputs = session
        .run(ort::inputs![input_tensor])
        .map_err(|error| format!("Failed to run inference: {}", error))?;

    // Get output tensor
    let output_tensor = outputs[0]
        .try_extract_tensor::<f32>()
        .map_err(|error| format!("Failed to extract output: {}", error))?;
    let output_slice = output_tensor.1;

    // Apply softmax and find max
    let mut softmax_output = vec![0.0f32; output_slice.len()];

    // Compute softmax
    let max_val = output_slice
        .iter()
        .fold(f32::NEG_INFINITY, |a, &b| a.max(b));
    let sum: f32 = output_slice.iter().map(|&x| (x - max_val).exp()).sum();
    for (i, &val) in output_slice.iter().enumerate() {
        softmax_output[i] = (val - max_val).exp() / sum;
    }

    // Find the class with highest probability
    let (class_idx, &confidence_val) = softmax_output
        .iter()
        .enumerate()
        .max_by(|(_, a), (_, b)| a.partial_cmp(b).unwrap())
        .unwrap();

    let labels = load_labels()?;
    let class_name = labels
        .get(class_idx)
        .map(String::from)
        .unwrap_or_else(|| format!("class_{}", class_idx));

    Ok((class_name, confidence_val as f64))
}

#[cfg(test)]
#[path = "classify_image_test.rs"]
mod tests;
