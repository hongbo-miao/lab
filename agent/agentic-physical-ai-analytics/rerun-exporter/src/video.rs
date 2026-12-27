//! Join an episode camera's clips into one MP4 without re-encoding, with ffmpeg.
//!
//! The Recording layer keeps each camera's video as short clips that each start on a keyframe, so
//! a recording carries exactly the episode's frames and needs no seek.

use anyhow::{Context, Result, bail};
use ffmpeg_sidecar::command::FfmpegCommand;

/// Join MP4 clips, in order, into one MP4 by copying their packets.
pub fn join(clips: &[Vec<u8>]) -> Result<Vec<u8>> {
    match clips {
        [] => bail!("no clips to join"),
        [clip] => return Ok(clip.clone()),
        _ => {}
    }
    let folder = tempfile::tempdir()?;
    let mut list = String::new();
    for (index, clip) in clips.iter().enumerate() {
        let path = folder.path().join(format!("{index}.mp4"));
        std::fs::write(&path, clip)?;
        list.push_str(&format!("file '{}'\n", path.display()));
    }
    let list_path = folder.path().join("clips.txt");
    std::fs::write(&list_path, list)?;
    let output = folder.path().join("joined.mp4");
    let mut child = FfmpegCommand::new()
        .hide_banner()
        .args(["-f", "concat", "-safe", "0"])
        .input(&list_path)
        .args(["-map", "0:v:0", "-c", "copy", "-f", "mp4"])
        .output(&output)
        .spawn()
        .context("run ffmpeg")?;
    let errors: Vec<String> = child.iter()?.filter_errors().collect();
    if !child.wait()?.success() {
        bail!("ffmpeg failed to join clips: {}", errors.join("; "));
    }
    Ok(std::fs::read(&output)?)
}

#[cfg(test)]
pub mod tests {
    use std::path::Path;

    use super::*;

    /// An H.264 test clip of `frames` frames, starting on a keyframe, with no B-frames.
    pub fn clip(frames: u32, fps: u32) -> Vec<u8> {
        let folder = tempfile::tempdir().unwrap();
        let path = folder.path().join("clip.mp4");
        write_video(&path, frames, fps);
        std::fs::read(path).unwrap()
    }

    fn write_video(path: &Path, frames: u32, fps: u32) {
        let mut child = FfmpegCommand::new()
            .hide_banner()
            .args(["-f", "lavfi", "-i"])
            .arg(format!("testsrc=size=64x64:rate={fps}"))
            .args([
                "-frames:v",
                &frames.to_string(),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-bf",
                "0",
            ])
            .output(path)
            .spawn()
            .unwrap();
        let errors: Vec<String> = child.iter().unwrap().filter_errors().collect();
        assert!(child.wait().unwrap().success(), "{errors:?}");
    }

    fn frame_times(video: Vec<u8>) -> Vec<i64> {
        rerun::AssetVideo::from_file_contents(video, Some(rerun::MediaType::mp4()))
            .read_frame_timestamps_nanos()
            .unwrap()
    }

    #[test]
    fn join_keeps_every_frame_in_order() {
        let joined = join(&[clip(10, 10), clip(15, 10)]).unwrap();
        let times = frame_times(joined);
        assert_eq!(times.len(), 25);
        assert!(times.windows(2).all(|pair| pair[0] < pair[1]));
    }

    #[test]
    fn join_of_one_clip_is_the_clip() {
        let one = clip(5, 10);
        assert_eq!(join(std::slice::from_ref(&one)).unwrap(), one);
        assert!(join(&[]).is_err());
    }
}
