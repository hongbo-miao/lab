//! The Recording layer: table schemas shared by the Python writer and the Rust readers, and, with
//! the `reader` feature, readers on the lance crate.

pub mod schema;

#[cfg(feature = "reader")]
pub mod reader;

pub use schema::*;
