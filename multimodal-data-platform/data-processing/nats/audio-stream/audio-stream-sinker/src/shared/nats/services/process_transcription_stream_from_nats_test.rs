use super::*;

#[test]
fn test_consumer_waits_for_full_batch() {
    let config = AppConfig::get();
    let consumer_config = build_consumer_config(config).unwrap();

    assert!(consumer_config.ack_wait > Duration::from_secs(config.parquet_flush_interval_s));
    assert!(consumer_config.max_ack_pending >= config.parquet_batch_size as i64);
}

#[test]
fn test_deserialize_transcription_with_unaligned_payload() {
    let mut message = capnp::message::Builder::new_default();
    message
        .init_root::<transcription_capnp::transcription::Builder>()
        .set_text("hello");
    let payload = capnp::serialize::write_message_to_words(&message);

    for offset in 0..8 {
        let mut bytes = vec![0; offset];
        bytes.extend_from_slice(&payload);

        let row = deserialize_transcription(&bytes[offset..]).unwrap();
        assert_eq!(row.text, "hello");
    }
}
