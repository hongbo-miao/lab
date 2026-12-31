use ros_env::sensor_msgs::msg::LaserScan;

#[derive(Clone, Copy)]
pub struct StopZone {
    pub distance_m: f64,
    pub width_m: f64,
}

impl StopZone {
    pub fn grow(self, margin_m: f64) -> Self {
        Self {
            distance_m: self.distance_m + margin_m,
            width_m: self.width_m + 2.0 * margin_m,
        }
    }

    pub fn is_blocked(&self, scan: &LaserScan) -> bool {
        scan.ranges.iter().enumerate().any(|(index, &distance)| {
            let angle = f64::from(scan.angle_min) + index as f64 * f64::from(scan.angle_increment);
            (scan.range_min..=scan.range_max).contains(&distance)
                && self.contains(angle, f64::from(distance))
        })
    }

    fn contains(&self, angle: f64, distance: f64) -> bool {
        let ahead = distance * angle.cos();
        let side = distance * angle.sin();
        0.0 < ahead && ahead < self.distance_m && side.abs() < self.width_m / 2.0
    }
}

#[cfg(test)]
mod tests {
    use std::f32::consts::{FRAC_PI_2, PI};

    use super::*;

    const STOP_ZONE: StopZone = StopZone {
        distance_m: 0.9,
        width_m: 0.7,
    };

    // Four beams: behind, right, ahead, left
    fn get_scan(ranges: [f32; 4]) -> LaserScan {
        LaserScan {
            angle_min: -PI,
            angle_increment: FRAC_PI_2,
            range_min: 0.1,
            range_max: 10.0,
            ranges: ranges.as_slice().into(),
            ..Default::default()
        }
    }

    #[test]
    fn blocks_only_for_obstacles_ahead() {
        assert!(STOP_ZONE.is_blocked(&get_scan([5.0, 5.0, 0.5, 5.0])));
        assert!(!STOP_ZONE.is_blocked(&get_scan([5.0, 5.0, 1.0, 5.0])));
        assert!(!STOP_ZONE.is_blocked(&get_scan([0.5, 0.5, 5.0, 0.5])));
    }

    #[test]
    fn grows_by_margin() {
        let scan = get_scan([5.0, 5.0, 0.95, 5.0]);
        assert!(!STOP_ZONE.is_blocked(&scan));
        assert!(STOP_ZONE.grow(0.1).is_blocked(&scan));
    }

    #[test]
    fn ignores_invalid_ranges() {
        assert!(!STOP_ZONE.is_blocked(&get_scan([5.0, 5.0, 0.05, 5.0])));
        assert!(!STOP_ZONE.is_blocked(&get_scan([5.0, 5.0, f32::NAN, 5.0])));
    }
}
