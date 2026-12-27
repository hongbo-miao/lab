/// Counts how often each stress range happens, with the rainflow method (ASTM E1049).
#[derive(Default)]
pub struct RainflowCounter {
    turning_points: Vec<f32>,
    pub cycles: Vec<(f32, f32)>,
}

impl RainflowCounter {
    pub fn push(&mut self, sample: f32) {
        if let [.., previous, last] = self.turning_points[..] {
            let is_same_direction = (last - previous) * (sample - last) >= 0.0;
            if is_same_direction {
                self.turning_points.pop();
            } else {
                self.close_cycles();
            }
        }
        if self.turning_points.last() != Some(&sample) {
            self.turning_points.push(sample);
        }
    }

    /// Counts what is left as half cycles, and returns all (range, count) pairs.
    pub fn finish(mut self) -> Vec<(f32, f32)> {
        self.close_cycles();
        for pair in self.turning_points.windows(2) {
            self.cycles.push(((pair[1] - pair[0]).abs(), 0.5));
        }
        self.cycles
    }

    fn close_cycles(&mut self) {
        while let [.., first, second, third] = self.turning_points[..] {
            let previous_range = (second - first).abs();
            if (third - second).abs() < previous_range {
                break;
            }
            let length = self.turning_points.len();
            if length == 3 {
                self.cycles.push((previous_range, 0.5));
                self.turning_points.remove(0);
            } else {
                self.cycles.push((previous_range, 1.0));
                self.turning_points.drain(length - 3..length - 1);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_count_cycles_of_standard_example() {
        let mut counter = RainflowCounter::default();
        for sample in [-2.0, 1.0, -3.0, 5.0, -1.0, 3.0, -4.0, 4.0, -2.0] {
            counter.push(sample);
        }

        let mut cycles = counter.finish();
        cycles.sort_by(|a, b| a.partial_cmp(b).unwrap());

        // The example of ASTM E1049, figure 6
        assert_eq!(
            cycles,
            [
                (3.0, 0.5),
                (4.0, 0.5),
                (4.0, 1.0),
                (6.0, 0.5),
                (8.0, 0.5),
                (8.0, 0.5),
                (9.0, 0.5)
            ]
        );
    }

    #[test]
    fn test_ignore_samples_between_turning_points() {
        let mut counter = RainflowCounter::default();
        for sample in [0.0, 1.0, 2.0, 2.0, 3.0, 1.0, 0.0] {
            counter.push(sample);
        }

        assert_eq!(counter.finish(), [(3.0, 0.5), (3.0, 0.5)]);
    }
}
