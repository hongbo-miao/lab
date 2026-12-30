use super::get_level;

#[test]
fn measures_loudness() {
    assert_eq!(get_level(&[]), 0.0);
    assert_eq!(get_level(&[0.0, 0.0]), 0.0);
    assert_eq!(get_level(&[0.5, -0.5]), 0.5);
}
