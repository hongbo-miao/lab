use super::mix_to_mono;

#[test]
fn averages_the_channels() {
    let mono = mix_to_mono(&[1.0_f32, 0.0, -0.5, -0.5], 2).collect::<Vec<_>>();
    assert_eq!(mono, [0.5, -0.5]);
}

#[test]
fn scales_integer_samples() {
    let mono = mix_to_mono(&[i16::MIN, 0], 1).collect::<Vec<_>>();
    assert_eq!(mono, [-1.0, 0.0]);
}
