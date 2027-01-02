use serde::Deserialize;

#[derive(Debug, Deserialize, Clone)]
pub struct EgoPose {
    pub token: String,
    pub rotation: [f64; 4],
    pub translation: [f64; 3],
}
