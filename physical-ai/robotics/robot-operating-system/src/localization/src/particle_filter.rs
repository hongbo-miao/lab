use rand::{Rng, RngExt};
use rand_distr::{Distribution, Normal};

use crate::pose::Pose;
use crate::score_map::ScoreMap;

const PARTICLE_COUNT: usize = 1000;
const START_POSITION_ERROR_M: f64 = 0.5;
const START_YAW_ERROR_RAD: f64 = 0.4;
const MOVEMENT_ERROR: f64 = 0.2;
const MIN_POSITION_ERROR_M: f64 = 0.01;
const MIN_YAW_ERROR_RAD: f64 = 0.01;

/// Each particle is one guess of where the robot is
pub struct ParticleFilter {
    pub particles: Vec<Pose>,
    score_map: ScoreMap,
}

impl ParticleFilter {
    pub fn new(start: Pose, score_map: ScoreMap, rng: &mut impl Rng) -> Self {
        let mut filter = Self {
            particles: Vec::new(),
            score_map,
        };
        filter.spread(start, rng);
        filter
    }

    /// Spreads the guesses around a rough position
    pub fn spread(&mut self, start: Pose, rng: &mut impl Rng) {
        let position_error = get_normal(START_POSITION_ERROR_M);
        let yaw_error = get_normal(START_YAW_ERROR_RAD);
        self.particles = (0..PARTICLE_COUNT)
            .map(|_| Pose {
                x: start.x + position_error.sample(rng),
                y: start.y + position_error.sample(rng),
                yaw: start.yaw + yaw_error.sample(rng),
            })
            .collect();
    }

    /// Moves every guess like the wheels say, each with its own small error
    pub fn predict(&mut self, movement: Pose, rng: &mut impl Rng) {
        let distance = movement.x.hypot(movement.y);
        let position_error = get_normal(MIN_POSITION_ERROR_M + MOVEMENT_ERROR * distance);
        let yaw_error = get_normal(MIN_YAW_ERROR_RAD + MOVEMENT_ERROR * movement.yaw.abs());
        for particle in &mut self.particles {
            *particle = particle.compose(Pose {
                x: movement.x + position_error.sample(rng),
                y: movement.y + position_error.sample(rng),
                yaw: movement.yaw + yaw_error.sample(rng),
            });
        }
    }

    /// Keeps the guesses from which the lidar points land on walls and shelves of the map
    pub fn correct(&mut self, points: &[(f64, f64)], rng: &mut impl Rng) {
        let scores: Vec<f64> = self
            .particles
            .iter()
            .map(|particle| self.get_particle_score(particle, points))
            .collect();
        let best_score = scores.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        let weights: Vec<f64> = scores
            .iter()
            .map(|score| (score - best_score).exp())
            .collect();
        self.resample(&weights, rng);
    }

    fn get_particle_score(&self, particle: &Pose, points: &[(f64, f64)]) -> f64 {
        let (sin, cos) = particle.yaw.sin_cos();
        points
            .iter()
            .map(|(x, y)| {
                self.score_map.get(
                    particle.x + x * cos - y * sin,
                    particle.y + x * sin + y * cos,
                )
            })
            .sum()
    }

    /// Draws a new set of guesses, where a guess with twice the weight is copied twice as often
    fn resample(&mut self, weights: &[f64], rng: &mut impl Rng) {
        let step = weights.iter().sum::<f64>() / weights.len() as f64;
        let mut target = rng.random::<f64>() * step;
        let mut total = 0.0;
        let mut particles = Vec::with_capacity(self.particles.len());
        for (particle, weight) in self.particles.iter().zip(weights) {
            total += weight;
            while target < total {
                particles.push(*particle);
                target += step;
            }
        }
        self.particles = particles;
    }

    pub fn get_mean(&self) -> Pose {
        let count = self.particles.len() as f64;
        let sum = |get: fn(&Pose) -> f64| self.particles.iter().map(get).sum::<f64>();
        Pose {
            x: sum(|particle| particle.x) / count,
            y: sum(|particle| particle.y) / count,
            yaw: sum(|particle| particle.yaw.sin()).atan2(sum(|particle| particle.yaw.cos())),
        }
    }
}

fn get_normal(standard_deviation: f64) -> Normal<f64> {
    Normal::new(0.0, standard_deviation).expect("Standard deviation must be finite")
}

#[cfg(test)]
mod tests {
    use rand::SeedableRng;
    use rand::rngs::StdRng;
    use ros_env::nav_msgs::msg::OccupancyGrid;

    use super::*;

    const RESOLUTION_M: f64 = 0.05;
    const MAP_MARGIN_M: f64 = 0.5;
    const ROOM_WIDTH_M: f64 = 6.0;
    const ROOM_HEIGHT_M: f64 = 4.0;

    fn is_in_room(x: f64, y: f64, margin: f64) -> bool {
        (-margin..ROOM_WIDTH_M + margin).contains(&x)
            && (-margin..ROOM_HEIGHT_M + margin).contains(&y)
    }

    fn get_room_map() -> ScoreMap {
        let width = ((ROOM_WIDTH_M + 2.0 * MAP_MARGIN_M) / RESOLUTION_M).round() as usize;
        let height = ((ROOM_HEIGHT_M + 2.0 * MAP_MARGIN_M) / RESOLUTION_M).round() as usize;
        let mut grid = OccupancyGrid::default();
        grid.info.resolution = RESOLUTION_M as f32;
        grid.info.width = width as u32;
        grid.info.height = height as u32;
        grid.info.origin.position.x = -MAP_MARGIN_M;
        grid.info.origin.position.y = -MAP_MARGIN_M;
        grid.data = (0..width * height)
            .map(|index| {
                let x = ((index % width) as f64 + 0.5) * RESOLUTION_M - MAP_MARGIN_M;
                let y = ((index / width) as f64 + 0.5) * RESOLUTION_M - MAP_MARGIN_M;
                let is_wall = is_in_room(x, y, RESOLUTION_M) && !is_in_room(x, y, 0.0);
                if is_wall { 100 } else { 0 }
            })
            .collect();
        ScoreMap::new(&grid)
    }

    fn get_points(robot: Pose, person: Option<(f64, f64)>) -> Vec<(f64, f64)> {
        (0..36)
            .map(|index| {
                let angle = f64::from(index * 10).to_radians();
                let (sin, cos) = (robot.yaw + angle).sin_cos();
                let mut distance = 0.0;
                loop {
                    let x = robot.x + distance * cos;
                    let y = robot.y + distance * sin;
                    let is_in_person = person.is_some_and(|(person_x, person_y)| {
                        (x - person_x).hypot(y - person_y) < 0.25
                    });
                    if !is_in_room(x, y, 0.0) || is_in_person {
                        return (distance * angle.cos(), distance * angle.sin());
                    }
                    distance += 0.01;
                }
            })
            .collect()
    }

    fn assert_finds_robot(person: Option<(f64, f64)>) {
        let mut rng = StdRng::seed_from_u64(42);
        let mut robot = Pose {
            x: 1.5,
            y: 1.2,
            yaw: 0.0,
        };
        let start = Pose {
            x: 1.9,
            y: 1.5,
            yaw: 0.2,
        };
        let mut filter = ParticleFilter::new(start, get_room_map(), &mut rng);

        // The wheels report 20% more than the robot really moves
        let movement = Pose {
            x: 0.05,
            y: 0.0,
            yaw: 0.02,
        };
        let reported_movement = Pose {
            x: 0.06,
            y: 0.0,
            yaw: 0.024,
        };
        for _ in 0..40 {
            robot = robot.compose(movement);
            filter.predict(reported_movement, &mut rng);
            filter.correct(&get_points(robot, person), &mut rng);
        }

        let error = robot.inverse().compose(filter.get_mean());
        assert!(error.x.hypot(error.y) < 0.1, "{error:?}");
        assert!(error.yaw.abs() < 0.05, "{error:?}");
    }

    #[test]
    fn finds_robot_when_wheels_slip() {
        assert_finds_robot(None);
    }

    #[test]
    fn finds_robot_when_person_is_not_on_map() {
        assert_finds_robot(Some((3.5, 2.8)));
    }
}
