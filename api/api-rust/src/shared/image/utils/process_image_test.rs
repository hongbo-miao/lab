use opencv::core::{CV_8UC3, Mat, Scalar, Vector};
use opencv::imgcodecs::imencode_def;

use super::{IMAGE_SIZE, process_image};

#[test]
fn test_channels_are_in_rgb_order() {
    let red_bgr = Scalar::new(0.0, 0.0, 255.0, 0.0);
    let image = Mat::new_rows_cols_with_default(300, 400, CV_8UC3, red_bgr).unwrap();
    let mut image_data = Vector::<u8>::new();
    imencode_def(".png", &image, &mut image_data).unwrap();

    let tensor_data = process_image(image_data.as_slice()).unwrap();

    let pixels_per_channel = (IMAGE_SIZE * IMAGE_SIZE) as usize;
    let channel_values = [0, 1, 2].map(|channel| tensor_data[channel * pixels_per_channel]);
    let expected = [
        (1.0 - 0.485) / 0.229,
        (0.0 - 0.456) / 0.224,
        (0.0 - 0.406) / 0.225,
    ];
    for (value, expected_value) in channel_values.iter().zip(expected) {
        assert!((value - expected_value).abs() < 1e-5);
    }
}
