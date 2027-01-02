use super::{SERVER_SENT_EVENT_MANAGER, ServerSentEventMessage};

#[tokio::test]
async fn test_published_message_is_plain_json() {
    let mut receiver = SERVER_SENT_EVENT_MANAGER.subscribe();
    let message = ServerSentEventMessage {
        message_type: "police_audio_transcription".to_string(),
        stream_id: "chicago.police".to_string(),
        transcription: "hello".to_string(),
        timestamp: 1.5,
    };

    SERVER_SENT_EVENT_MANAGER
        .publish_json(&message)
        .await
        .unwrap();

    let data = receiver.recv().await.unwrap();
    let json: serde_json::Value = serde_json::from_str(&data).unwrap();
    assert_eq!(json["stream_id"], "chicago.police");
    assert_eq!(json["transcription"], "hello");
}
