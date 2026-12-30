use transcribe_cpp::VadSegment;

use super::find_pauses;

fn segment(start_sample: i64, end_sample: i64) -> VadSegment {
    let mut segment = VadSegment::default();
    segment.start_sample = start_sample;
    segment.end_sample = end_sample;
    segment
}

#[test]
fn finds_the_pauses() {
    let segments = [segment(0, 100), segment(110, 200), segment(240, 400)];
    assert_eq!(find_pauses(&segments, 400, 50), [(10, 105), (40, 220)]);
}

#[test]
fn ignores_pauses_near_the_ends() {
    let segments = [segment(0, 20), segment(60, 380), segment(390, 400)];
    assert!(find_pauses(&segments, 400, 50).is_empty());
}

#[test]
fn finds_nothing_in_speech_without_pauses() {
    assert!(find_pauses(&[segment(0, 400)], 400, 50).is_empty());
}
