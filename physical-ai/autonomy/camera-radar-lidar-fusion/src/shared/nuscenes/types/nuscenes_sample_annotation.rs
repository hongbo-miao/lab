use serde::Deserialize;

#[derive(Debug, Deserialize, Clone)]
pub struct NuscenesSampleAnnotation {
    pub sample_token: String,
    pub instance_token: String,
    pub translation: [f64; 3],
    pub size: [f64; 3],
    pub rotation: [f64; 4],
}
