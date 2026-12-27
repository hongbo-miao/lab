use std::sync::Arc;
use std::time::Duration;

use anyhow::Result;
use rand::rngs::StdRng;
use rand::seq::SliceRandom;
use rand::{RngExt, SeedableRng};

use crate::board::{CELL_SIZE, SCREEN_HEIGHT, SCREEN_WIDTH, all_cells, corner, draw_square};
use crate::click::SquareFinder;
use crate::evaluation::Options;
use crate::vision_model::VisionModel;

/// The first answers warm up the model and are not counted.
const WARM_UP_COUNT: usize = 5;

#[derive(Default)]
pub struct ModelResult {
    pub looks: Vec<Duration>,
    pub reads: Vec<Duration>,
    pub writes: Vec<Duration>,
    pub totals: Vec<Duration>,
    /// From the click to the middle of the square, in screen pixels
    pub distances: Vec<f64>,
    pub hit_count: usize,
}

/// Every cell of the grid in a random order, by its left top corner.
pub fn cell_corners(seed: u64) -> Vec<(u32, u32)> {
    let mut corners: Vec<_> = all_cells().map(corner).collect();
    corners.shuffle(&mut StdRng::seed_from_u64(seed));
    corners
}

/// As many squares that do not follow the grid, so that no two pictures are the same.
pub fn random_corners(seed: u64) -> Vec<(u32, u32)> {
    let mut random = StdRng::seed_from_u64(seed);
    all_cells()
        .map(|_| {
            (
                random.random_range(0..=SCREEN_WIDTH - CELL_SIZE),
                random.random_range(0..=SCREEN_HEIGHT - CELL_SIZE),
            )
        })
        .collect()
}

/// Time the model alone, with the square at the given places.
pub fn run(
    model: &mut VisionModel,
    options: Options,
    corners: &[(u32, u32)],
) -> Result<ModelResult> {
    let warm_up = &corners[corners.len() - WARM_UP_COUNT..];

    let mut finder = SquareFinder::new(options);
    let mut result = ModelResult::default();
    for (index, corner) in warm_up.iter().chain(corners).enumerate() {
        let screen = Arc::new(draw_square(*corner));
        let (answer, click) = finder.find(model, &screen, |_| Ok(()))?;
        if index < WARM_UP_COUNT {
            continue;
        }
        result.looks.push(answer.look);
        result.reads.push(answer.read);
        result.writes.push(answer.write);
        result.totals.push(answer.look + answer.read + answer.write);
        let half = f64::from(CELL_SIZE) / 2.0;
        let (x, y) = click.unwrap_or((f64::INFINITY, f64::INFINITY));
        let (dx, dy) = (
            x - f64::from(corner.0) - half,
            y - f64::from(corner.1) - half,
        );
        result.hit_count += usize::from(dx.abs() < half && dy.abs() < half);
        result.distances.push(dx.hypot(dy));
    }
    Ok(result)
}
