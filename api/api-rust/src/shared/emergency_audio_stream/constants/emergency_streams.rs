use std::collections::HashMap;
use std::sync::LazyLock;

#[derive(Clone)]
pub struct FireStreamInfo {
    #[allow(dead_code)]
    pub name: &'static str,
    pub nats_subject: &'static str,
    #[allow(dead_code)]
    pub location: &'static str,
}

pub static EMERGENCY_STREAMS: LazyLock<HashMap<&'static str, FireStreamInfo>> =
    LazyLock::new(|| {
        let mut emergency_streams_map = HashMap::new();
        emergency_streams_map.insert(
            "lincoln.fire",
            FireStreamInfo {
                name: "Lincoln Fire",
                nats_subject: "EMERGENCY_AUDIO_STREAMS.lincoln.fire",
                location: "Lincoln, NE",
            },
        );
        emergency_streams_map
    });
