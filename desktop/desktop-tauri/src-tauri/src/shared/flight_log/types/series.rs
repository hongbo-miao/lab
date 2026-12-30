use serde::Serialize;

#[derive(Debug, Default, PartialEq, Serialize)]
pub struct Series {
    pub times: Vec<f64>,
    pub values: Vec<f64>,
}
