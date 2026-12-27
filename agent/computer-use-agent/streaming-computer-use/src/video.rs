use std::ptr;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::Sender;
use std::sync::{Arc, Condvar, Mutex};
use std::time::{Duration, Instant};

use anyhow::Result;
use image::RgbImage;
use openh264::OpenH264API;
use openh264::decoder::Decoder;
use openh264::encoder::{BitRate, Encoder, EncoderConfig, FrameRate, UsageType};
use openh264::formats::{RgbSliceU8, YUVBuffer, YUVSource};

use crate::board::{SCREEN_HEIGHT, SCREEN_WIDTH};
use crate::peer::Outgoing;

pub const FRAME_INTERVAL: Duration = Duration::from_nanos(1_000_000_000 / 30);
/// WebRTC counts video time in steps of 1/90000 s
const VIDEO_CLOCK_RATE: u64 = 90_000;
const BITS_PER_SECOND: u32 = 3_000_000;

/// A pretend screen that can be filmed
pub trait Screen: Sync {
    fn draw(&self) -> RgbImage;
    fn changes(&self) -> &ChangeSignal;
}

/// Tells the camera about a change, like the screen capture of an operating system does.
#[derive(Default)]
pub struct ChangeSignal {
    count: Mutex<usize>,
    has_changed: Condvar,
}

impl ChangeSignal {
    pub fn notify(&self) {
        *self.count.lock().unwrap() += 1;
        self.has_changed.notify_all();
    }

    fn count(&self) -> usize {
        *self.count.lock().unwrap()
    }

    /// Wait until there are more changes than the given count, but not longer than the timeout.
    fn wait_for_newer(&self, seen_count: usize, timeout: Duration) {
        let count = self.count.lock().unwrap();
        let _unused = self
            .has_changed
            .wait_timeout_while(count, timeout, |count| *count <= seen_count)
            .unwrap();
    }
}

/// Film the pretend screen at 30 frames per second and at every change, until told to stop.
/// `on_capture` gets every picture and its time on the video clock, before it is sent.
pub fn film(
    screen: &impl Screen,
    needs_keyframe: &AtomicBool,
    is_stopped: &AtomicBool,
    outgoing: &Sender<Outgoing>,
    mut on_capture: impl FnMut(&Arc<RgbImage>, u64),
) -> Result<()> {
    let config = EncoderConfig::new()
        .bitrate(BitRate::from_bps(BITS_PER_SECOND))
        .max_frame_rate(FrameRate::from_hz(30.0))
        .usage_type(UsageType::ScreenContentRealTime)
        .skip_frames(false);
    let mut encoder = Encoder::with_api_config(OpenH264API::from_source(), config)?;
    let size = (SCREEN_WIDTH as usize, SCREEN_HEIGHT as usize);
    let mut yuv = YUVBuffer::new(size.0, size.1);
    let started_at = Instant::now();
    while !is_stopped.load(Ordering::Relaxed) {
        let change_count = screen.changes().count();
        let time = started_at.elapsed().as_micros() as u64 * VIDEO_CLOCK_RATE / 1_000_000;
        let picture = Arc::new(screen.draw());
        on_capture(&picture, time);
        yuv.read_rgb8(RgbSliceU8::new(picture.as_raw(), size));
        if needs_keyframe.swap(false, Ordering::Relaxed) {
            encoder.force_intra_frame();
        }
        let data = encoder.encode(&yuv)?.to_vec();
        if !data.is_empty() && outgoing.send(Outgoing::Video(data, time)).is_err() {
            break;
        }
        screen
            .changes()
            .wait_for_newer(change_count, FRAME_INTERVAL);
    }
    Ok(())
}

pub struct VideoDecoder {
    decoder: Decoder,
}

impl VideoDecoder {
    pub fn new() -> Result<Self> {
        Ok(Self {
            decoder: Decoder::new()?,
        })
    }

    pub fn decode(&mut self, data: &[u8]) -> Result<Option<RgbImage>> {
        let Some(yuv) = self.decoder.decode(data)? else {
            return Ok(None);
        };
        let (width, height) = yuv.dimensions();
        let mut image = RgbImage::new(width as u32, height as u32);
        yuv.write_rgb8(&mut image);
        Ok(Some(image))
    }
}

#[derive(Clone)]
pub struct Frame {
    pub picture: Arc<RgbImage>,
    /// When it was filmed, on the video clock
    pub time: u64,
}

/// Holds only the newest frame, so that old frames never queue up.
#[derive(Default)]
pub struct NewestFrame {
    frame: Mutex<Option<Frame>>,
    has_changed: Condvar,
}

impl NewestFrame {
    pub fn set(&self, picture: RgbImage, time: u64) {
        let picture = Arc::new(picture);
        *self.frame.lock().unwrap() = Some(Frame { picture, time });
        self.has_changed.notify_all();
    }

    /// Wait until the given number of newer frames has arrived.
    pub fn wait_for_newer(&self, count: usize, timeout: Duration) -> Option<Frame> {
        let mut newest = self.frame.lock().unwrap().clone();
        for _ in 0..count {
            newest = Some(self.wait_for(timeout, |frame| {
                newest
                    .as_ref()
                    .is_none_or(|old| !ptr::eq(&*old.picture, frame))
            })?);
        }
        newest
    }

    pub fn wait_for(
        &self,
        timeout: Duration,
        is_wanted: impl Fn(&RgbImage) -> bool,
    ) -> Option<Frame> {
        let (frame, result) = self
            .has_changed
            .wait_timeout_while(self.frame.lock().unwrap(), timeout, |frame| {
                !frame
                    .as_ref()
                    .is_some_and(|frame| is_wanted(&frame.picture))
            })
            .unwrap();
        if result.timed_out() {
            None
        } else {
            frame.clone()
        }
    }
}
