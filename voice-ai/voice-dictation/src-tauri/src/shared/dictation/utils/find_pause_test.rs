use transcribe_cpp::VadSegment;

use super::find_pause;

fn segment(start_sample: i64, end_sample: i64) -> VadSegment {
    let mut segment = VadSegment::default();
    segment.start_sample = start_sample;
    segment.end_sample = end_sample;
    segment
}

#[test]
fn finds_the_longest_pause() {
    let segments = [segment(0, 100), segment(110, 200), segment(240, 400)];
    assert_eq!(find_pause(&segments, 400, 50), Some(220));
}

#[test]
fn ignores_pauses_near_the_ends() {
    let segments = [segment(0, 20), segment(60, 380), segment(390, 400)];
    assert_eq!(find_pause(&segments, 400, 50), None);
}

#[test]
fn finds_nothing_in_speech_without_pauses() {
    assert_eq!(find_pause(&[segment(0, 400)], 400, 50), None);
}
