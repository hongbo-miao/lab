//! Native core of recording-lance: the table schemas from recording-lance-core, and image
//! decoding, model input, frame bookkeeping and Arrow batch building.
//!
//! The Python package keeps the public API; this module defines the tables and does the per-pixel
//! and per-row work.

mod batches;
mod images;
mod model_input;
mod video;

use std::sync::Arc;

use pyo3::prelude::*;
use pyo3::types::PyDict;
use pyo3_arrow::PySchema;
use recording_lance_core as core;

/// Every table's schema as a pyarrow Schema, by table name.
#[pyfunction]
fn table_schemas(py: Python<'_>) -> PyResult<Bound<'_, PyDict>> {
    let schemas = PyDict::new(py);
    for table in core::TABLES {
        let schema = core::table_schema(table).expect("every table has a schema");
        schemas.set_item(table, PySchema::new(Arc::new(schema)).into_pyarrow(py)?)?;
    }
    Ok(schemas)
}

#[pymodule]
fn _core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("SCHEMA_VERSION", core::SCHEMA_VERSION)?;
    module.add("SESSIONS_TABLE", core::SESSIONS)?;
    module.add("EPISODES_TABLE", core::EPISODES)?;
    module.add("SIGNALS_TABLE", core::SIGNALS)?;
    module.add("TIMESERIES_TABLE", core::TIMESERIES)?;
    module.add("VIDEO_SEGMENTS_TABLE", core::VIDEO_SEGMENTS)?;
    module.add("VIDEO_FRAMES_TABLE", core::VIDEO_FRAMES)?;
    module.add("LOGS_TABLE", core::LOGS)?;
    module.add("POINT_CLOUDS_TABLE", core::POINT_CLOUDS)?;
    module.add("BLOB_COLUMNS", core::BLOB_COLUMNS.to_vec())?;
    module.add("SOURCE_FORMATS", core::SOURCE_FORMATS.to_vec())?;
    module.add("ORIGINS", core::ORIGINS.to_vec())?;
    module.add("SIGNAL_ROLES", core::SIGNAL_ROLES.to_vec())?;
    module.add("LOG_LEVELS", core::LOG_LEVELS.to_vec())?;
    module.add("POINT_FIELD_TYPES", core::POINT_FIELD_TYPES.to_vec())?;
    module.add_function(wrap_pyfunction!(table_schemas, module)?)?;
    module.add_function(wrap_pyfunction!(images::decode_encoded_image, module)?)?;
    module.add_function(wrap_pyfunction!(images::raw_image_to_rgb, module)?)?;
    module.add_function(wrap_pyfunction!(
        model_input::images_to_model_input,
        module
    )?)?;
    module.add_function(wrap_pyfunction!(video::pad_to_even, module)?)?;
    module.add_class::<video::SegmentFrames>()?;
    module.add_function(wrap_pyfunction!(batches::build_timeseries_batch, module)?)?;
    Ok(())
}
