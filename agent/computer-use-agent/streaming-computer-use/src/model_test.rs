use std::sync::Arc;
use std::time::Duration;

use anyhow::Result;
use rand::SeedableRng;
use rand::rngs::StdRng;
use rand::seq::SliceRandom;

use crate::board::{all_cells, draw, is_hit, middle};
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

/// Time the model alone, on every position of the square in a random order.
pub fn run(model: &mut VisionModel, options: Options, seed: u64) -> Result<ModelResult> {
    let mut cells: Vec<_> = all_cells().collect();
    cells.shuffle(&mut StdRng::seed_from_u64(seed));
    let warm_up_cells = cells[cells.len() - WARM_UP_COUNT..].to_vec();

    let mut finder = SquareFinder::new(options);
    let mut result = ModelResult::default();
    for (index, cell) in warm_up_cells.into_iter().chain(cells).enumerate() {
        let (answer, click) = finder.find(model, &Arc::new(draw(cell)), |_| Ok(()))?;
        if index < WARM_UP_COUNT {
            continue;
        }
        result.looks.push(answer.look);
        result.reads.push(answer.read);
        result.writes.push(answer.write);
        result.totals.push(answer.look + answer.read + answer.write);
        result.hit_count += usize::from(click.is_some_and(|click| is_hit(cell, click)));
        result.distances.push(click.map_or(f64::INFINITY, |(x, y)| {
            let (middle_x, middle_y) = middle(cell);
            (x - middle_x).hypot(y - middle_y)
        }));
    }
    Ok(result)
}
