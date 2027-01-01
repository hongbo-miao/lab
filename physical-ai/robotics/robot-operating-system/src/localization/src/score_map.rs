use ros_env::nav_msgs::msg::OccupancyGrid;

const OCCUPIED: i8 = 100;
const LIDAR_ERROR_M: f64 = 0.2;
const MAX_DISTANCE_M: f64 = 1.0;

/// Scores a lidar point by its distance to the nearest wall or shelf on the map
pub struct ScoreMap {
    origin_x: f64,
    origin_y: f64,
    resolution: f64,
    width: usize,
    scores: Vec<f64>,
}

impl ScoreMap {
    pub fn new(grid: &OccupancyGrid) -> Self {
        let resolution = f64::from(grid.info.resolution);
        let width = grid.info.width as usize;
        let height = grid.info.height as usize;
        let reach = (MAX_DISTANCE_M / resolution) as usize;

        // Points far from everything on the map, such as on a person, all get the same low score
        let mut distances = vec![MAX_DISTANCE_M; grid.data.len()];
        for (index, _) in grid
            .data
            .iter()
            .enumerate()
            .filter(|(_, cell)| **cell == OCCUPIED)
        {
            let (column, row) = (index % width, index / width);
            for near_row in row.saturating_sub(reach)..(row + reach + 1).min(height) {
                for near_column in column.saturating_sub(reach)..(column + reach + 1).min(width) {
                    let cells =
                        (near_column.abs_diff(column) as f64).hypot(near_row.abs_diff(row) as f64);
                    let distance = &mut distances[near_row * width + near_column];
                    *distance = distance.min(cells * resolution);
                }
            }
        }

        Self {
            origin_x: grid.info.origin.position.x,
            origin_y: grid.info.origin.position.y,
            resolution,
            width,
            scores: distances.into_iter().map(get_score).collect(),
        }
    }

    pub fn get(&self, x: f64, y: f64) -> f64 {
        let column = (x - self.origin_x) / self.resolution;
        let row = (y - self.origin_y) / self.resolution;
        if column < 0.0 || row < 0.0 || column as usize >= self.width {
            return get_score(MAX_DISTANCE_M);
        }
        self.scores
            .get(row as usize * self.width + column as usize)
            .copied()
            .unwrap_or_else(|| get_score(MAX_DISTANCE_M))
    }
}

fn get_score(distance: f64) -> f64 {
    -(distance / LIDAR_ERROR_M).powi(2) / 2.0
}
