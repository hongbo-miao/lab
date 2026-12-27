use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender};
use std::time::Duration;

use anyhow::Result;
use image::RgbImage;

use crate::change::is_changed;
use crate::click::SquareFinder;
use crate::evaluation::Options;
use crate::peer::Outgoing;
use crate::video::NewestFrame;
use crate::vision_model::VisionModel;

const STOP_CHECK_INTERVAL: Duration = Duration::from_millis(100);

/// The model side: stop the mouse and ask the model whenever the screen has changed.
pub fn watch(
    model: &mut VisionModel,
    options: Options,
    newest_frame: &NewestFrame,
    done_messages: &Receiver<()>,
    outgoing: &Sender<Outgoing>,
    is_stopped: &AtomicBool,
) -> Result<()> {
    let mut finder = SquareFinder::new(options);
    let mut last_picture: Option<Arc<RgbImage>> = None;
    let mut may_look = true;
    while !is_stopped.load(Ordering::Relaxed) {
        if !options.watch_while_moving && !may_look {
            match done_messages.recv_timeout(STOP_CHECK_INTERVAL) {
                Ok(()) => may_look = true,
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => break,
            }
            continue;
        }
        let Some(frame) = newest_frame.wait_for(STOP_CHECK_INTERVAL, |frame| {
            last_picture
                .as_deref()
                .is_none_or(|last_picture| is_changed(last_picture, frame))
        }) else {
            continue;
        };
        // With a reflex, the computer side already took care of the mouse
        if options.watch_while_moving && !options.reflex && last_picture.is_some() {
            // Thinking takes time, and the mouse may still be on its way to the old place
            outgoing.send(Outgoing::Text("stop".to_owned()))?;
        }
        if options.move_at_once
            && let Some(area) = finder.changed_area(&frame.picture)
        {
            let (x, y) = area.middle();
            outgoing.send(Outgoing::Text(format!("move {x:.0} {y:.0}")))?;
        }
        let (_, click) = finder.find(model, &frame.picture, |(x, y)| {
            if options.move_early {
                outgoing.send(Outgoing::Text(format!("move {x:.0} {y:.0}")))?;
            }
            Ok(())
        })?;
        // A click outside the screen counts as a miss
        let (x, y) = click.unwrap_or((-1.0, -1.0));
        outgoing.send(Outgoing::Text(format!(
            "click {x:.0} {y:.0} {}",
            frame.time
        )))?;
        last_picture = Some(frame.picture);
        may_look = false;
    }
    Ok(())
}
