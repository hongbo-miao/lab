use crate::shared::flight_log::types::series::Series;

/// Keeps the lowest and highest sample of each bucket, so short spikes stay visible.
pub fn downsample(samples: &[(f64, f64)], bucket_count: usize) -> Series {
    if samples.len() <= bucket_count * 2 {
        let (times, values) = samples.iter().copied().unzip();
        return Series { times, values };
    }
    let mut series = Series::default();
    for bucket in samples.chunks(samples.len().div_ceil(bucket_count)) {
        let mut low = 0;
        let mut high = 0;
        for (index, (_, value)) in bucket.iter().enumerate() {
            if *value < bucket[low].1 {
                low = index;
            }
            if *value > bucket[high].1 {
                high = index;
            }
        }
        let mut indexes = vec![low.min(high), low.max(high)];
        indexes.dedup();
        for index in indexes {
            series.times.push(bucket[index].0);
            series.values.push(bucket[index].1);
        }
    }
    series
}

#[cfg(test)]
#[path = "downsample_test.rs"]
mod tests;
