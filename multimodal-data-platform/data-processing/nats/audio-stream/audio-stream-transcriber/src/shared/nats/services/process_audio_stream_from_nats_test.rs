use std::collections::HashMap;
use std::f32::consts::TAU;

use zuoer::SpeechOptions;

use super::process_stream_samples;
use crate::shared::silero_vad::services::silero_vad_processor::SileroVadProcessor;

fn build_vowel(pitch_hz: f32) -> Vec<i16> {
    (0..32_000)
        .map(|index| {
            let phase = TAU * index as f32 / 16_000.0;
            let voice: f32 = (1..=30)
                .map(|harmonic| {
                    let frequency_hz = pitch_hz * harmonic as f32;
                    let loudness: f32 = [300.0, 2_300.0, 3_000.0]
                        .iter()
                        .map(|formant_hz| (-((frequency_hz - formant_hz) / 120.0).powi(2)).exp())
                        .sum();
                    loudness * (phase * frequency_hz).sin()
                })
                .sum();
            let syllable = 0.5 - 0.5 * (phase * 4.0).cos();
            (voice * syllable * 5_000.0) as i16
        })
        .collect()
}

#[test]
fn test_interleaved_streams_keep_their_own_audio() {
    // The lowest threshold lets a synthetic vowel count as speech
    let speech_options = SpeechOptions::new().with_start_threshold(SpeechOptions::MIN_THRESHOLD);
    let streams = [
        ("lincoln.fire", build_vowel(160.0)),
        ("lincoln.police", build_vowel(100.0)),
    ];

    let mut processors = HashMap::new();
    let mut interleaved_segments: HashMap<&str, Vec<Vec<i16>>> = HashMap::new();
    for chunk_start in (0..32_000).step_by(1_600) {
        for (stream_id, samples) in &streams {
            let chunk = &samples[chunk_start..chunk_start + 1_600];
            let segments =
                process_stream_samples(&mut processors, stream_id, chunk, &speech_options).unwrap();
            interleaved_segments
                .entry(stream_id)
                .or_default()
                .extend(segments.into_iter().map(|segment| segment.pcm_samples));
        }
    }

    for (stream_id, samples) in &streams {
        let mut segments = interleaved_segments.remove(stream_id).unwrap();
        let final_segment = processors.get_mut(*stream_id).unwrap().finalize();
        segments.extend(final_segment.map(|segment| segment.pcm_samples));

        let mut processor = SileroVadProcessor::new(speech_options.clone()).unwrap();
        let mut expected_segments = processor.process_samples(samples).unwrap();
        expected_segments.extend(processor.finalize());
        let expected_segments: Vec<Vec<i16>> = expected_segments
            .into_iter()
            .map(|segment| segment.pcm_samples)
            .collect();

        assert!(!expected_segments.is_empty());
        assert_eq!(segments, expected_segments);
    }
}
