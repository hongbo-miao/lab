use opencv::core::{CV_8UC3, Mat, Scalar, Vector};
use opencv::imgcodecs::imencode_def;

use super::classify_image;

// CI has no model file, so there both calls must report the same load error
#[test]
fn test_second_image_gives_same_result_as_first() {
    let image = Mat::new_rows_cols_with_default(300, 400, CV_8UC3, Scalar::all(128.0)).unwrap();
    let mut image_data = Vector::<u8>::new();
    imencode_def(".png", &image, &mut image_data).unwrap();

    let first_result = classify_image(image_data.as_slice());
    let second_result = classify_image(image_data.as_slice());

    assert_eq!(first_result, second_result);
}
