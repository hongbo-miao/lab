use std::collections::HashMap;
use std::iter;
use std::sync::Arc;
use std::time::Duration;

use anyhow::Result;
use image::{RgbImage, imageops};

use crate::board::{PART_PICTURE, Position, SCREEN_PICTURE};
use crate::change::{Area, changed_area};
use crate::evaluation::Options;
use crate::question::{Answer, Question};
use crate::vision_model::VisionModel;

const SYSTEM_PROMPT: &str = include_str!("computer_use_system.md");
pub const COORDINATE_RANGE: f64 = 1000.0;
/// How much of the screen around a change the model gets to see
const SURROUNDINGS: f64 = 1.7;

pub fn square_instructions() -> String {
    format!("<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n<|im_start|>user\n")
}

/// Shrink or enlarge a part of the screen to a size that the model is prepared for.
pub fn take_picture(screen: &RgbImage, area: Area, (width, height): (u32, u32)) -> RgbImage {
    let part = imageops::crop_imm(screen, area.left, area.top, area.width, area.height);
    imageops::resize(&*part, width, height, imageops::FilterType::CatmullRom)
}

/// Finds the square, and remembers what it saw and wrote before.
pub struct SquareFinder {
    options: Options,
    last_look: Option<(Arc<RgbImage>, Position)>,
    /// For the whole screen, and for a part of it
    past_answers: [Vec<String>; 2],
    /// The newest answer for a change at the same place in the picture
    answers_by_place: HashMap<(u32, u32, u32), String>,
}

impl SquareFinder {
    pub fn new(options: Options) -> Self {
        Self {
            options,
            last_look: None,
            past_answers: [vec![], vec![]],
            answers_by_place: HashMap::new(),
        }
    }

    /// Where something new appeared since the last look.
    pub fn changed_area(&self, screen: &RgbImage) -> Option<Area> {
        let (last_screen, last_click) = self.last_look.as_ref()?;
        changed_area(last_screen, screen, *last_click)
    }

    /// Return where to click. `on_corner` gets the corner of the box as soon as the model wrote it.
    pub fn find(
        &mut self,
        model: &mut VisionModel,
        screen: &Arc<RgbImage>,
        mut on_corner: impl FnMut(Position) -> Result<()>,
    ) -> Result<(Answer, Option<Position>)> {
        let part = self
            .options
            .look_at_change
            .then(|| self.changed_area(screen))
            .flatten()
            .and_then(|change| {
                let size = (f64::from(change.width.max(change.height)) * SURROUNDINGS) as u32;
                (size <= screen.height() / 2).then(|| (change, change.surroundings(size, screen)))
            });
        // Qwen writes a box around something on the whole screen, and the click for a small part of it
        let (area, picture_size, after_picture, answer_start, number_count) = match part {
            Some((_, part)) => (
                part,
                PART_PICTURE,
                "Click the center of the blue square.",
                r#"{"action": "left_click", "coordinate": ["#,
                2,
            ),
            None => (
                Area::all_of(screen),
                SCREEN_PICTURE,
                "Locate the blue square, output its bbox coordinates using JSON format.",
                "```json\n[\n\t{\"bbox_2d\": [",
                4,
            ),
        };

        let past_answers = &mut self.past_answers[usize::from(part.is_some())];
        let place = part.map(|(change, part)| {
            let offset = (change.left - part.left, change.top - part.top);
            (offset.0, offset.1, part.width)
        });
        let first_guess = match part {
            Some((change, part)) => place
                .and_then(|place| self.answers_by_place.get(&place).cloned())
                .unwrap_or_else(|| write_middle(change, part)),
            None => past_answers.last().cloned().unwrap_or_default(),
        };
        let guess = |text: &str| guess_rest(&first_guess, past_answers, text);
        let certain: fn(&str) -> &'static str = match part {
            Some(_) => |text| certain_text(text, 2),
            None => |text| certain_text(text, 4),
        };
        let question = Question {
            after_picture,
            answer_start,
            max_answer_tokens: 30,
            certain_text: self.options.skip_certain_text.then_some(certain),
            guess: self.options.guess_answer.then_some(&guess),
        };
        let mut has_corner = false;
        let picture = take_picture(screen, area, picture_size);
        let answer = model.answer(&picture, &question, |text| {
            if !has_corner
                && part.is_none()
                && let Some(corner) = parse_corner(text)
            {
                has_corner = true;
                on_corner(to_screen(corner, area))?;
            }
            let can_stop_early = self.options.skip_certain_text || self.options.guess_answer;
            Ok(text.contains(']') || (can_stop_early && is_complete(text, number_count)))
        })?;
        let click = parse_click(&answer.text, number_count).map(|click| to_screen(click, area));
        if let Some(click) = click {
            let numbers = answer.text.split(']').next().unwrap_or_default();
            past_answers.push(numbers.to_owned());
            if let Some(place) = place {
                self.answers_by_place.insert(place, numbers.to_owned());
            }
            self.last_look = Some((Arc::clone(screen), click));
        }
        Ok((answer, click))
    }
}

/// The middle of the change, the way the model writes a place.
fn write_middle(change: Area, part: Area) -> String {
    let (x, y) = change.middle();
    let write = |position: f64, start: u32| {
        (position - f64::from(start)) / f64::from(part.width) * COORDINATE_RANGE
    };
    format!("{:.0}, {:.0}", write(x, part.left), write(y, part.top))
}

/// Guess the rest from the first guess, or from the newest past answer that starts the same way.
/// Without one, keep the end of the first guess.
fn guess_rest(first_guess: &str, past_answers: &[String], text: &str) -> String {
    let same_start = iter::once(first_guess)
        .chain(past_answers.iter().rev().map(String::as_str))
        .find_map(|answer| answer.strip_prefix(text));
    if let Some(rest) = same_start {
        return rest.to_owned();
    }
    let number_index = text.matches(", ").count();
    let digit_count = text.rsplit(", ").next().unwrap_or_default().len();
    let start = first_guess
        .split(", ")
        .take(number_index)
        .map(|number| number.len() + 2)
        .sum::<usize>();
    let rest = first_guess.get(start..).unwrap_or_default();
    let number_length = rest.split(", ").next().unwrap_or_default().len();
    rest[digit_count.min(number_length)..].to_owned()
}

/// Read the "x, y]" or "left, top, right, bottom]" that the model wrote, on its 0 to 1000 scale.
fn parse_click(text: &str, number_count: usize) -> Option<Position> {
    let numbers: Vec<_> = text
        .split(|character: char| !character.is_ascii_digit())
        .filter_map(|part| part.parse::<f64>().ok())
        .take(number_count)
        .collect();
    match numbers[..] {
        [x, y] if number_count == 2 => Some((x, y)),
        [left, top, right, bottom] => {
            Some((f64::midpoint(left, right), f64::midpoint(top, bottom)))
        }
        _ => None,
    }
}

/// Turn a place on the model's 0 to 1000 scale into screen pixels.
fn to_screen((x, y): Position, area: Area) -> Position {
    (
        f64::from(area.left) + x / COORDINATE_RANGE * f64::from(area.width),
        f64::from(area.top) + y / COORDINATE_RANGE * f64::from(area.height),
    )
}

/// The middle of a box, in screen pixels.
pub fn box_middle([left, top, right, bottom]: [f64; 4], area: Area) -> Position {
    to_screen(
        (f64::midpoint(left, right), f64::midpoint(top, bottom)),
        area,
    )
}

/// Nothing is larger than 1000, so a number above 100 cannot get another digit.
fn is_number_complete(number: &str) -> bool {
    number.parse::<u32>().is_ok_and(|number| number > 100)
}

/// What has to follow the unfinished answer, or nothing if the model has to decide.
fn certain_text(text: &str, number_count: usize) -> &'static str {
    let last_part = text.rsplit(' ').next().unwrap_or_default();
    if is_complete(text, number_count) {
        ""
    } else if last_part.ends_with(',') {
        " "
    } else if is_number_complete(last_part) {
        ", "
    } else {
        ""
    }
}

fn is_complete(text: &str, number_count: usize) -> bool {
    let mut numbers = text.split(", ");
    text.contains(']')
        || numbers
            .nth(number_count - 1)
            .is_some_and(is_number_complete)
}

/// The left top corner of the box, as soon as the unfinished answer has it.
fn parse_corner(text: &str) -> Option<Position> {
    let mut parts = text.split(", ");
    let (left, top) = (parts.next()?, parts.next()?);
    // Without a separator behind it, the number may still get another digit
    parts.next()?;
    Some((left.parse().ok()?, top.parse().ok()?))
}

pub fn median_ms(mut durations: Vec<Duration>) -> f64 {
    durations.sort();
    durations[durations.len() / 2].as_secs_f64() * 1000.0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn skips_only_what_can_only_come_next() {
        for (text, expected) in [
            ("45", ""),
            ("450", ", "),
            // This may still become 1000
            ("100", ""),
            ("1000", ", "),
            ("41,", " "),
            ("41, ", ""),
            ("41, 16, 149, 158", ""),
        ] {
            assert_eq!(certain_text(text, 4), expected, "{text}");
        }
    }

    #[test]
    fn knows_when_the_answer_is_complete() {
        assert!(is_complete("41, 16, 149, 158", 4));
        assert!(is_complete("0, 0, 100, 100],", 4));
        assert!(!is_complete("0, 0, 100, 100", 4));
        assert!(!is_complete("41, 16, 149, ", 4));
        assert!(is_complete("500, 499", 2));
        assert!(!is_complete("500, 49", 2));
    }

    #[test]
    fn finds_the_corner_before_the_answer_is_finished() {
        assert_eq!(parse_corner("500, 50"), None);
        assert_eq!(parse_corner("500, 500, "), Some((500.0, 500.0)));
    }

    #[test]
    fn clicks_the_point_or_the_middle_of_the_box() {
        let area = Area {
            left: 100,
            top: 0,
            width: 200,
            height: 200,
        };
        for (text, number_count) in [("400, 400, 600, 600]", 4), ("500, 500", 2)] {
            let click = parse_click(text, number_count).unwrap();
            assert_eq!(to_screen(click, area), (200.0, 100.0));
        }
        assert_eq!(parse_click("400, 400", 4), None);
    }

    #[test]
    fn guesses_from_past_answers() {
        let past = ["270, 340, 600, 660", "284, 300, 680, 680"].map(str::to_owned);
        let newest = past[1].as_str();
        assert_eq!(guess_rest(newest, &past, ""), newest);
        assert_eq!(guess_rest(newest, &past, "27"), "0, 340, 600, 660");
        assert_eq!(guess_rest(newest, &past, "9"), "84, 300, 680, 680");
        assert_eq!(guess_rest(newest, &past, "284, 30, 7"), "80, 680");
        assert_eq!(guess_rest("", &[], "9"), "");
    }

    #[test]
    fn guesses_the_middle_of_the_change() {
        let area = |left, top, size| Area {
            left,
            top,
            width: size,
            height: size,
        };
        assert_eq!(write_middle(area(0, 60, 80), area(0, 0, 200)), "200, 500");
    }
}
