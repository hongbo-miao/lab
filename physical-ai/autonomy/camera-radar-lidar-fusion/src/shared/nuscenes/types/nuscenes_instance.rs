use serde::Deserialize;

#[derive(Debug, Deserialize, Clone)]
pub struct NuscenesInstance {
    pub token: String,
    pub category_token: String,
}
