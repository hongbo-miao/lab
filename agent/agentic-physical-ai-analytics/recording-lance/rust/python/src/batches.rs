use std::sync::Arc;

use arrow_array::{ArrayRef, Float64Array, Int64Array, ListArray, RecordBatch, StringArray};
use arrow_buffer::OffsetBuffer;
use arrow_schema::{DataType, Field};
use numpy::{PyReadonlyArray1, PyReadonlyArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3_arrow::PyRecordBatch;
use recording_lance_core::timeseries_schema;

/// One row of values per timestamp, flattened.
struct ValueRows {
    flat: Vec<f64>,
    lengths: Vec<usize>,
}

impl ValueRows {
    fn extract(values: &Bound<'_, PyAny>) -> PyResult<Self> {
        if let Ok(matrix) = values.extract::<PyReadonlyArray2<f64>>() {
            let matrix = matrix.as_array();
            let (num_rows, width) = matrix.dim();
            return Ok(Self {
                flat: matrix.iter().copied().collect(),
                lengths: vec![width; num_rows],
            });
        }
        if let Ok(column) = values.extract::<PyReadonlyArray1<f64>>() {
            let column = column.as_array();
            return Ok(Self {
                flat: column.iter().copied().collect(),
                lengths: vec![1; column.len()],
            });
        }
        let rows: Vec<Vec<f64>> = values.extract()?;
        Ok(Self {
            lengths: rows.iter().map(Vec::len).collect(),
            flat: rows.into_iter().flatten().collect(),
        })
    }

    fn into_list_array(self) -> ListArray {
        ListArray::new(
            Arc::new(Field::new_list_field(DataType::Float64, true)),
            OffsetBuffer::from_lengths(self.lengths),
            Arc::new(Float64Array::from(self.flat)),
            None,
        )
    }
}

/// Build one signal's timeseries rows as a pyarrow RecordBatch.
///
/// `values` is a float64 matrix (one row per timestamp), a float64 vector, or a list of rows
/// that may differ in length.
#[pyfunction]
#[pyo3(signature = (session_id, episode_id, signal, relative_time_ns, values))]
pub fn build_timeseries_batch<'py>(
    py: Python<'py>,
    session_id: &str,
    episode_id: &str,
    signal: &str,
    relative_time_ns: PyReadonlyArray1<'py, i64>,
    values: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    let times = relative_time_ns.as_array().to_vec();
    let num_rows = times.len();
    let rows = ValueRows::extract(values)?;
    if rows.lengths.len() != num_rows {
        return Err(PyValueError::new_err(format!(
            "Signal {signal:?} has {num_rows} timestamps but {} value rows",
            rows.lengths.len()
        )));
    }
    let columns: Vec<ArrayRef> = vec![
        Arc::new(StringArray::from(vec![session_id; num_rows])),
        Arc::new(StringArray::from(vec![episode_id; num_rows])),
        Arc::new(StringArray::from(vec![signal; num_rows])),
        Arc::new(Int64Array::from(times)),
        Arc::new(rows.into_list_array()),
    ];
    let batch = RecordBatch::try_new(Arc::new(timeseries_schema()), columns)
        .map_err(|error| PyValueError::new_err(error.to_string()))?;
    PyRecordBatch::new(batch).into_pyarrow(py)
}
