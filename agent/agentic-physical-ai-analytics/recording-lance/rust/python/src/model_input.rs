use fast_image_resize::images::{Image, ImageRef};
use fast_image_resize::{FilterType, PixelType, ResizeAlg, ResizeOptions, Resizer};
use numpy::ndarray::Array4;
use numpy::{IntoPyArray, PyArray4, PyReadonlyArray3};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use rayon::prelude::*;

/// Resize so the shorter side is resize_shorter_side_px (bicubic, as Pillow's BICUBIC), crop the
/// center crop_size_px square, and scale to (pixel / 255 - mean) / std. Returns float32 of shape
/// (len(images), 3, crop_size_px, crop_size_px), the layout vision models take. Images are RGB uint8
/// arrays of shape (height_px, width_px, 3), done in parallel.
#[pyfunction]
pub fn images_to_model_input<'py>(
    py: Python<'py>,
    images: Vec<PyReadonlyArray3<'py, u8>>,
    resize_shorter_side_px: u32,
    crop_size_px: u32,
    mean: [f32; 3],
    std: [f32; 3],
) -> PyResult<Bound<'py, PyArray4<f32>>> {
    let mut sources = Vec::with_capacity(images.len());
    for image in &images {
        let (height_px, width_px, channels) = image.as_array().dim();
        let pixels = image
            .as_slice()
            .map_err(|_| PyValueError::new_err("Images must be C-contiguous"))?;
        if channels != 3 {
            return Err(PyValueError::new_err(
                "Images must be RGB, shape (height_px, width_px, 3)",
            ));
        }
        sources.push((width_px as u32, height_px as u32, pixels));
    }
    let crop = crop_size_px as usize;
    let plane = crop * crop;
    let mut output = vec![0f32; sources.len() * 3 * plane];
    py.detach(|| {
        output
            .par_chunks_mut(3 * plane)
            .zip(sources.par_iter())
            .try_for_each(|(out, &(width_px, height_px, pixels))| {
                let scale = f64::from(resize_shorter_side_px) / f64::from(width_px.min(height_px));
                // Rounded half to even, as Python's round()
                let resized_width = (f64::from(width_px) * scale).round_ties_even() as u32;
                let resized_height = (f64::from(height_px) * scale).round_ties_even() as u32;
                if resized_width < crop_size_px || resized_height < crop_size_px {
                    return Err("The crop is larger than the resized image".to_string());
                }
                let source = ImageRef::new(width_px, height_px, pixels, PixelType::U8x3)
                    .map_err(|error| error.to_string())?;
                let mut resized = Image::new(resized_width, resized_height, PixelType::U8x3);
                Resizer::new()
                    .resize(
                        &source,
                        &mut resized,
                        &ResizeOptions::new()
                            .resize_alg(ResizeAlg::Convolution(FilterType::CatmullRom))
                            .use_alpha(false),
                    )
                    .map_err(|error| error.to_string())?;
                let left = ((resized_width - crop_size_px) / 2) as usize;
                let top = ((resized_height - crop_size_px) / 2) as usize;
                let row_bytes = resized_width as usize * 3;
                let buffer = resized.buffer();
                let scales = std.map(|value| 1.0 / (255.0 * value));
                let offsets = [0, 1, 2].map(|channel| mean[channel] / std[channel]);
                for y in 0..crop {
                    let row = &buffer[(top + y) * row_bytes + left * 3..][..crop * 3];
                    for (x, pixel) in row.as_chunks::<3>().0.iter().enumerate() {
                        for channel in 0..3 {
                            out[channel * plane + y * crop + x] =
                                f32::from(pixel[channel]) * scales[channel] - offsets[channel];
                        }
                    }
                }
                Ok(())
            })
    })
    .map_err(PyValueError::new_err)?;
    let array = Array4::from_shape_vec((sources.len(), 3, crop, crop), output)
        .map_err(|error| PyValueError::new_err(error.to_string()))?;
    Ok(array.into_pyarray(py))
}
