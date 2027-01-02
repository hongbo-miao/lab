use serde::Deserialize;

#[derive(Debug, Deserialize, Clone)]
pub struct NuscenesCategory {
    pub token: String,
    pub name: String,
}
