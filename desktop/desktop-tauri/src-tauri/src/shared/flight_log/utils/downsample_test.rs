use super::downsample;

#[test]
fn keeps_every_sample_when_they_fit() {
    let series = downsample(&[(0.0, 1.0), (1.0, 2.0)], 1);
    assert_eq!(series.times, [0.0, 1.0]);
    assert_eq!(series.values, [1.0, 2.0]);
}

#[test]
fn keeps_a_single_sample_spike() {
    let mut samples = (0..10_000)
        .map(|index| (f64::from(index), 0.0))
        .collect::<Vec<_>>();
    samples[4_321].1 = 9.0;
    let series = downsample(&samples, 100);
    assert!(series.times.len() <= 200);
    assert!(series.times.is_sorted());
    let spike = series.values.iter().position(|value| *value == 9.0);
    assert_eq!(spike.map(|index| series.times[index]), Some(4_321.0));
}
