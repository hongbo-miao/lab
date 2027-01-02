use serde::Deserialize;

#[derive(Debug, Deserialize)]
pub struct NuscenesSampleData {
    pub sample_token: String,
    pub ego_pose_token: String,
    pub calibrated_sensor_token: String,
    pub filename: String,
    pub is_key_frame: bool,
    pub width: u32,
    pub height: u32,
}
