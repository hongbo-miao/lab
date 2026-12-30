use zuoer::SpeechOptions;

use super::SileroVadProcessor;

#[test]
fn test_silence_has_no_speech_segment() {
    let mut processor = SileroVadProcessor::new(SpeechOptions::new()).unwrap();

    let segments = processor.process_samples(&vec![0; 16_000]).unwrap();

    assert!(segments.is_empty());
    assert!(processor.finalize().is_none());
}
