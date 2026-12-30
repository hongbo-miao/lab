fn push_message(log: &mut Vec<u8>, kind: u8, body: &[u8]) {
    log.extend((body.len() as u16).to_le_bytes());
    log.push(kind);
    log.extend(body);
}

/// Builds a ULog file: https://docs.px4.io/main/en/dev_log/ulog_file_format
pub fn create_test_log(topics: &[(&str, &[(u64, f32)])]) -> Vec<u8> {
    let mut log = b"ULog\x01\x12\x35\x01".to_vec();
    log.extend(0_u64.to_le_bytes());
    push_message(&mut log, b'B', &[0; 40]);
    for (name, _) in topics {
        let format = format!("{name}:uint64_t timestamp;float value;");
        push_message(&mut log, b'F', format.as_bytes());
    }
    for (id, (name, _)) in topics.iter().enumerate() {
        let mut body = vec![0];
        body.extend((id as u16).to_le_bytes());
        body.extend(name.as_bytes());
        push_message(&mut log, b'A', &body);
    }
    for (id, (_, samples)) in topics.iter().enumerate() {
        for (timestamp, value) in *samples {
            let mut body = (id as u16).to_le_bytes().to_vec();
            body.extend(timestamp.to_le_bytes());
            body.extend(value.to_le_bytes());
            push_message(&mut log, b'D', &body);
        }
    }
    log
}
