use std::sync::Arc;

use arrow_array::{ArrayRef, Int64Array, RecordBatch, StringArray};
use numpy::ndarray::{Array3, s};
use numpy::{IntoPyArray, PyArray3, PyReadonlyArray3};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3_arrow::PyRecordBatch;
use recording_lance_core::video_frames_schema;

const NANOSECONDS_PER_MICROSECOND: i64 = 1_000;

/// Grow an odd height or width by one, repeating the edge pixels, since yuv420p needs even sizes.
#[pyfunction]
pub fn pad_to_even<'py>(
    py: Python<'py>,
    image: PyReadonlyArray3<'py, u8>,
) -> PyResult<Bound<'py, PyArray3<u8>>> {
    let source = image.as_array();
    let (height, width, channels) = source.dim();
    let (padded_height, padded_width) = (height + height % 2, width + width % 2);
    let row_bytes = width * channels;
    let padded_row_bytes = padded_width * channels;
    let mut padded = Vec::with_capacity(padded_height * padded_row_bytes);
    let contiguous = source.as_slice();
    for row in 0..height {
        // Copy whole rows; only fall back to element-wise copying for non-contiguous arrays
        match contiguous {
            Some(pixels) => {
                padded.extend_from_slice(&pixels[row * row_bytes..(row + 1) * row_bytes])
            }
            None => padded.extend(source.slice(s![row, .., ..]).iter()),
        }
        if width % 2 == 1 {
            let last_pixel = padded.len() - channels;
            padded.extend_from_within(last_pixel..last_pixel + channels);
        }
    }
    if height % 2 == 1 && height > 0 {
        let last_row = padded.len() - padded_row_bytes;
        padded.extend_from_within(last_row..);
    }
    let array = Array3::from_shape_vec((padded_height, padded_width, channels), padded)
        .map_err(|error| PyValueError::new_err(error.to_string()))?;
    Ok(array.into_pyarray(py))
}

/// Times of the frames in one video clip.
#[pyclass(module = "recording_lance._core")]
pub struct SegmentFrames {
    clip_start_ns: i64,
    last_clip_time_us: i64,
    relative_time_ns: Vec<i64>,
    clip_time_us: Vec<i64>,
}

#[pymethods]
impl SegmentFrames {
    #[new]
    fn new(clip_start_ns: i64) -> Self {
        Self {
            clip_start_ns,
            last_clip_time_us: -1,
            relative_time_ns: Vec::new(),
            clip_time_us: Vec::new(),
        }
    }

    /// Record a frame and return its presentation time in microseconds from the clip start.
    /// MP4 needs strictly increasing timestamps, so duplicates are nudged forward by 1 microsecond.
    fn add(&mut self, relative_time_ns: i64) -> i64 {
        let clip_time_us = ((relative_time_ns - self.clip_start_ns)
            .div_euclid(NANOSECONDS_PER_MICROSECOND))
        .max(self.last_clip_time_us + 1);
        self.last_clip_time_us = clip_time_us;
        self.relative_time_ns.push(relative_time_ns);
        self.clip_time_us.push(clip_time_us);
        clip_time_us
    }

    #[getter]
    fn last_time_ns(&self) -> i64 {
        self.relative_time_ns
            .last()
            .copied()
            .unwrap_or(self.clip_start_ns)
    }

    #[getter]
    fn relative_time_ns(&self) -> Vec<i64> {
        self.relative_time_ns.clone()
    }

    #[getter]
    fn clip_time_us(&self) -> Vec<i64> {
        self.clip_time_us.clone()
    }

    fn __len__(&self) -> usize {
        self.relative_time_ns.len()
    }

    /// Build this clip's video_frames rows as a pyarrow RecordBatch.
    #[pyo3(signature = (session_id, episode_id, camera, segment_id, first_frame_index))]
    fn to_video_frames_batch<'py>(
        &self,
        py: Python<'py>,
        session_id: &str,
        episode_id: &str,
        camera: &str,
        segment_id: &str,
        first_frame_index: i64,
    ) -> PyResult<Bound<'py, PyAny>> {
        let frame_count = self.relative_time_ns.len();
        let columns: Vec<ArrayRef> = vec![
            Arc::new(StringArray::from(vec![session_id; frame_count])),
            Arc::new(StringArray::from(vec![episode_id; frame_count])),
            Arc::new(StringArray::from(vec![segment_id; frame_count])),
            Arc::new(StringArray::from(vec![camera; frame_count])),
            Arc::new(Int64Array::from_iter_values(
                (0..frame_count as i64).map(|position| first_frame_index + position),
            )),
            Arc::new(Int64Array::from(self.relative_time_ns.clone())),
            Arc::new(Int64Array::from_iter_values(
                self.clip_time_us
                    .iter()
                    .map(|time_us| time_us * NANOSECONDS_PER_MICROSECOND),
            )),
        ];
        let batch = RecordBatch::try_new(Arc::new(video_frames_schema()), columns)
            .map_err(|error| PyValueError::new_err(error.to_string()))?;
        PyRecordBatch::new(batch).into_pyarrow(py)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn duplicate_timestamps_are_nudged_forward() {
        let mut frames = SegmentFrames::new(1_000_000);
        assert_eq!(frames.add(1_000_000), 0);
        assert_eq!(frames.add(1_000_000), 1);
        assert_eq!(frames.add(1_100_000), 100);
        assert_eq!(frames.add(1_000_500), 101);
        assert_eq!(frames.last_time_ns(), 1_000_500);
    }
}
