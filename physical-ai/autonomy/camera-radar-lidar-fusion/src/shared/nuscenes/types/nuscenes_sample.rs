use serde::Deserialize;

#[derive(Debug, Deserialize)]
pub struct NuscenesSample {
    pub token: String,
    pub next: String,
}
