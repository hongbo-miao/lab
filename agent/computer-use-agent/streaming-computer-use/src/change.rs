use image::RgbImage;

use crate::board::Position;

const SAMPLE_STEP: usize = 4;
const MIN_COLOR_CHANGE: u8 = 100;
const MIN_CHANGED_SAMPLES: usize = 50;
/// Changes in touching tiles belong together
const TILE_SIZE: u32 = 16;

/// A part of the screen, in pixels
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Area {
    pub left: u32,
    pub top: u32,
    pub width: u32,
    pub height: u32,
}

impl Area {
    pub fn all_of(screen: &RgbImage) -> Self {
        Self {
            left: 0,
            top: 0,
            width: screen.width(),
            height: screen.height(),
        }
    }

    pub fn middle(self) -> Position {
        (
            f64::from(self.left) + f64::from(self.width) / 2.0,
            f64::from(self.top) + f64::from(self.height) / 2.0,
        )
    }

    fn contains(self, (x, y): Position) -> bool {
        (f64::from(self.left)..f64::from(self.left + self.width)).contains(&x)
            && (f64::from(self.top)..f64::from(self.top + self.height)).contains(&y)
    }

    /// A square with the same middle, moved so that it stays on the screen.
    pub fn surroundings(self, size: u32, screen: &RgbImage) -> Self {
        let start = |start: u32, length: u32, end: u32| {
            (start + length / 2)
                .saturating_sub(size / 2)
                .min(end - size)
        };
        Self {
            left: start(self.left, self.width, screen.width()),
            top: start(self.top, self.height, screen.height()),
            width: size,
            height: size,
        }
    }
}

/// Compare a few pixels, and ignore the small differences that video compression makes.
fn changed_samples(before: &RgbImage, after: &RgbImage) -> Vec<(u32, u32)> {
    let rows = before.rows().zip(after.rows()).enumerate();
    rows.step_by(SAMPLE_STEP)
        .flat_map(|(y, (old_row, new_row))| {
            let pixels = old_row.zip(new_row).enumerate().step_by(SAMPLE_STEP);
            pixels
                .filter(|(_, (old, new))| old[0].abs_diff(new[0]) > MIN_COLOR_CHANGE)
                .map(move |(x, _)| (x as u32, y as u32))
        })
        .collect()
}

pub fn is_changed(before: &RgbImage, after: &RgbImage) -> bool {
    changed_samples(before, after).len() > MIN_CHANGED_SAMPLES
}

/// The one part of the screen that changed somewhere else than at the last click.
pub fn changed_area(before: &RgbImage, after: &RgbImage, last_click: Position) -> Option<Area> {
    let mut tiles: Vec<_> = changed_samples(before, after)
        .into_iter()
        .map(|(x, y)| (x / TILE_SIZE, y / TILE_SIZE))
        .collect();
    tiles.sort_unstable();
    tiles.dedup();

    let mut areas = vec![];
    while let Some(first) = tiles.pop() {
        let mut group = vec![first];
        let mut index = 0;
        while let Some(&(x, y)) = group.get(index) {
            group.extend(tiles.extract_if(.., |tile| {
                tile.0.abs_diff(x) <= 1 && tile.1.abs_diff(y) <= 1
            }));
            index += 1;
        }
        let left = group.iter().map(|tile| tile.0).min()?;
        let top = group.iter().map(|tile| tile.1).min()?;
        let right = group.iter().map(|tile| tile.0).max()? + 1;
        let bottom = group.iter().map(|tile| tile.1).max()? + 1;
        areas.push(Area {
            left: left * TILE_SIZE,
            top: top * TILE_SIZE,
            width: (right - left) * TILE_SIZE,
            height: (bottom - top) * TILE_SIZE,
        });
    }
    areas.retain(|area| !area.contains(last_click));
    match areas[..] {
        [area] => Some(area),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::board::{draw, middle};

    #[test]
    fn finds_where_the_square_went() {
        let area = changed_area(&draw((2, 3)), &draw((9, 5)), middle((2, 3)));
        assert_eq!(area.map(Area::middle), Some(middle((9, 5))));
    }

    #[test]
    fn does_not_choose_between_two_changes() {
        // The last click was not on the square
        let area = changed_area(&draw((2, 3)), &draw((9, 5)), middle((6, 6)));
        assert_eq!(area, None);
        assert!(!is_changed(&draw((2, 3)), &draw((2, 3))));
    }

    #[test]
    fn stays_on_the_screen() {
        let screen = draw((0, 0));
        let area = Area {
            left: 1200,
            top: 0,
            width: 80,
            height: 80,
        };
        let surroundings = area.surroundings(200, &screen);
        assert_eq!((surroundings.left, surroundings.top), (1080, 0));
    }
}
