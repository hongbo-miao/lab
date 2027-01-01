use anyhow::Result;
use opencv::core::{Mat, MatTraitConst, MatTraitConstManual};
use opencv::imgproc::{COLOR_BGR2RGB, cvt_color_def};
use rerun as rr;

pub fn log_rerun_image(
    recording: &rr::RecordingStream,
    image: &Mat,
    entity_path: &str,
) -> Result<()> {
    let mut rgb_image = Mat::default();
    cvt_color_def(image, &mut rgb_image, COLOR_BGR2RGB)?;

    let height = rgb_image.rows() as u32;
    let width = rgb_image.cols() as u32;
    let image_data = rgb_image.data_bytes()?;

    recording.log(
        entity_path,
        &rr::Image::from_rgb24(image_data, [width, height]),
    )?;

    Ok(())
}
