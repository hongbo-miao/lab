use rand::rngs::SmallRng;
use rand::{RngExt, SeedableRng};

pub const FLIGHT_COUNT: usize = 50;
pub const SAMPLES_PER_FLIGHT: usize = 360_000;

/// Simulates one hour of wing stress at 100 Hz, in megapascals.
pub fn simulate_flight(aircraft: u64, flight: usize) -> Vec<f32> {
    let mut random = SmallRng::seed_from_u64(aircraft * 1_000 + flight as u64);
    let turbulence = random.random_range(2.0..3.0);
    // Each aircraft has one flight through a storm and one hard landing
    let has_storm = flight == (aircraft as usize * 7) % FLIGHT_COUNT;
    let has_hard_landing = flight == (aircraft as usize * 11 + 5) % FLIGHT_COUNT;

    let mut gust = 0.0;
    (0..SAMPLES_PER_FLIGHT)
        .map(|index| {
            let progress = index as f32 / SAMPLES_PER_FLIGHT as f32;
            let lift = 60.0 * (progress.min(1.0 - progress) * 10.0).min(1.0);
            let is_in_storm = has_storm && (0.4..0.5).contains(&progress);
            let strength = if is_in_storm {
                turbulence * 2.5
            } else {
                turbulence
            };
            gust = 0.9 * gust + strength * random.random_range(-1.0..1.0f32);
            let is_landing = has_hard_landing && index == SAMPLES_PER_FLIGHT - 100;
            lift + gust - if is_landing { 90.0 } else { 0.0 }
        })
        .collect()
}
