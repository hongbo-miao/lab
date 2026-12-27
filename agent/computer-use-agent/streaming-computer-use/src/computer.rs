use std::sync::Arc;
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender};
use std::time::{Duration, Instant};

use anyhow::{Context, Result, bail};
use image::RgbImage;

use crate::board::{Board, MOUSE_TRAVEL, Position};
use crate::change::{Area, changed_area, is_changed};
use crate::peer::Outgoing;
use crate::video::FRAME_INTERVAL;
use crate::waiting::receive_until;

// Chosen, not measured
const TARGET_MOVES_AFTER: Duration = Duration::from_millis(100);
const COMMAND_TIMEOUT: Duration = Duration::from_secs(10);

pub struct StepResult {
    /// From the square moving to the click that follows it
    pub elapsed: Duration,
    /// From the square moving to the model's click reaching the computer side
    pub answered_after: Duration,
    pub old_place_click_count: usize,
    pub is_hit: bool,
}

struct Mouse {
    /// Unknown while only the rough direction is known
    click_position: Option<Position>,
    commanded_at: Instant,
}

#[derive(Debug, PartialEq)]
pub enum Command {
    /// Start moving, and wait for the exact place to click
    Move(Position),
    /// Click on a place that the model saw at this time on the video clock
    Click(Position, u64),
    /// Click on a field and type into it
    Fill(Position, String),
    Stop,
    /// The computer side saw a change itself, at this time and maybe at a clear place
    Notice(Option<Position>, u64),
}

/// Starts the mouse as soon as the computer's own screen changes, without waiting for the network.
pub struct Reflex<'a> {
    board: &'a Board,
    last_screen: Option<Arc<RgbImage>>,
}

impl<'a> Reflex<'a> {
    pub fn new(board: &'a Board) -> Self {
        Self {
            board,
            last_screen: None,
        }
    }

    pub fn look(&mut self, screen: &Arc<RgbImage>, time: u64) -> Option<Command> {
        let last_screen = self.last_screen.replace(Arc::clone(screen))?;
        is_changed(&last_screen, screen).then(|| {
            // The old square was where the mouse was going
            let area = changed_area(&last_screen, screen, self.board.mouse_goal());
            Command::Notice(area.map(Area::middle), time)
        })
    }
}

pub fn parse_command(text: &str) -> Option<Command> {
    if text == "stop" {
        return Some(Command::Stop);
    }
    let (name, numbers) = text.split_once(' ')?;
    let mut parts = numbers.splitn(3, ' ');
    let position = (parts.next()?.parse().ok()?, parts.next()?.parse().ok()?);
    match name {
        "fill" => Some(Command::Fill(position, parts.next()?.to_owned())),
        "move" => Some(Command::Move(position)),
        "click" => Some(Command::Click(position, parts.next()?.parse().ok()?)),
        _ => None,
    }
}

/// The computer side: move a simulated mouse, and let a newer command change its course.
pub fn run_step(
    board: &Board,
    commands: &Receiver<(Instant, Command)>,
    outgoing: &Sender<Outgoing>,
) -> Result<StepResult> {
    // The random part keeps the steps from falling into the rhythm of the video
    let moves_after = TARGET_MOVES_AFTER + FRAME_INTERVAL.mul_f64(rand::random());
    let mut first_commanded_at = None;
    let mut target_moved_at: Option<Instant> = None;
    let mut answered_at = None;
    let mut noticed_at = 0;
    let mut mouse: Option<Mouse> = None;
    let mut old_place_click_count = 0;
    loop {
        let target_moves_at = first_commanded_at
            .filter(|_| target_moved_at.is_none())
            .map(|commanded_at| commanded_at + moves_after);
        let mouse_arrives_at = mouse
            .as_ref()
            .filter(|mouse| mouse.click_position.is_some())
            .map(|mouse| mouse.commanded_at + MOUSE_TRAVEL);
        let next_event_at = target_moves_at.into_iter().chain(mouse_arrives_at).min();

        let deadline = next_event_at.unwrap_or_else(|| Instant::now() + COMMAND_TIMEOUT);
        match receive_until(commands, deadline) {
            Ok((received_at, Command::Notice(place, time))) => {
                noticed_at = time;
                mouse = None;
                if let Some(position) = place {
                    board.move_mouse(position, received_at + MOUSE_TRAVEL);
                    first_commanded_at.get_or_insert(received_at);
                    mouse = Some(Mouse {
                        click_position: None,
                        commanded_at: received_at,
                    });
                } else {
                    board.stop_mouse();
                }
                continue;
            }
            // The model looked at a screen that has changed since then
            Ok((_, Command::Click(_, seen_at))) if seen_at < noticed_at => continue,
            Ok((_, Command::Stop)) => {
                board.stop_mouse();
                mouse = None;
                continue;
            }
            Ok((
                received_at,
                command @ (Command::Move(position) | Command::Click(position, _)),
            )) => {
                // A mouse that is already on its way only changes its direction
                let commanded_at = mouse
                    .as_ref()
                    .filter(|mouse| mouse.click_position.is_none())
                    .map_or(received_at, |mouse| mouse.commanded_at);
                board.move_mouse(position, commanded_at + MOUSE_TRAVEL);
                first_commanded_at.get_or_insert(commanded_at);
                if matches!(command, Command::Click(..)) {
                    answered_at = Some(received_at);
                }
                mouse = Some(Mouse {
                    click_position: matches!(command, Command::Click(..)).then_some(position),
                    commanded_at,
                });
                continue;
            }
            Ok((_, Command::Fill(..))) => bail!("the square cannot be filled in"),
            Err(RecvTimeoutError::Timeout) if next_event_at.is_none() => {
                bail!("the model side sent no command")
            }
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => bail!("the connection closed"),
        }

        if next_event_at == target_moves_at {
            board.move_target();
            target_moved_at = Some(Instant::now());
            continue;
        }
        let arrived_mouse = mouse.take().context("the mouse is not moving")?;
        let moved_at = target_moved_at.context("the square has not moved yet")?;
        let click_position = arrived_mouse
            .click_position
            .context("the mouse does not know where to click")?;
        let is_hit = board.click(click_position);
        if arrived_mouse.commanded_at < moved_at {
            old_place_click_count += 1;
            outgoing.send(Outgoing::Text("done".to_owned()))?;
            continue;
        }
        return Ok(StepResult {
            elapsed: moved_at.elapsed(),
            answered_after: answered_at
                .context("the model did not answer")?
                .saturating_duration_since(moved_at),
            old_place_click_count,
            is_hit,
        });
    }
}

/// Move the square and let the model side look again.
pub fn start_next_step(board: &Board, outgoing: &Sender<Outgoing>) -> Result<()> {
    board.move_target();
    outgoing.send(Outgoing::Text("done".to_owned()))?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use std::sync::mpsc::channel;
    use std::thread;

    use super::*;
    use crate::board::middle;
    use crate::video::Screen;

    #[test]
    fn notices_where_the_square_went() {
        let board = Board::new(0);
        board.move_mouse(middle(board.target()), Instant::now());
        let mut reflex = Reflex::new(&board);
        assert_eq!(reflex.look(&Arc::new(board.draw()), 1), None);
        assert_eq!(reflex.look(&Arc::new(board.draw()), 2), None);
        board.move_target();
        let expected = Command::Notice(Some(middle(board.target())), 3);
        assert_eq!(reflex.look(&Arc::new(board.draw()), 3), Some(expected));
    }

    #[test]
    fn reads_commands() {
        assert_eq!(
            parse_command("click 10 20 3000"),
            Some(Command::Click((10.0, 20.0), 3000))
        );
        assert_eq!(parse_command("click 10 20"), None);
    }

    #[test]
    fn ignores_a_click_on_an_old_screen() {
        let board = Board::new(0);
        let (sender, commands) = channel();
        let (outgoing, _messages) = channel();
        let board = &board;
        let old_place = middle(board.target());
        let send = |command| sender.send((Instant::now(), command)).unwrap();
        thread::scope(|scope| {
            let step = scope.spawn(move || run_step(board, &commands, &outgoing).unwrap());
            send(Command::Click(old_place, 1));
            while middle(board.target()) == old_place {
                thread::sleep(Duration::from_millis(1));
            }
            let new_place = middle(board.target());
            send(Command::Notice(Some(new_place), 5));
            send(Command::Click(old_place, 4));
            // Later than the mouse, which has to wait for it
            thread::sleep(MOUSE_TRAVEL + Duration::from_millis(50));
            send(Command::Click(new_place, 5));
            let result = step.join().unwrap();
            assert!(result.is_hit);
            assert!(result.elapsed >= MOUSE_TRAVEL + Duration::from_millis(50));
        });
    }
}
