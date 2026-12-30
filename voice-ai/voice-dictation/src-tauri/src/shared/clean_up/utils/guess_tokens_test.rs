use super::guess_tokens;

#[test]
fn starts_with_the_spoken_text() {
    assert_eq!(guess_tokens(&[5, 6, 7], &[], &mut 0), [5, 6, 7]);
}

#[test]
fn goes_on_after_the_last_tokens() {
    let mut place = 0;
    assert_eq!(
        guess_tokens(&[5, 6, 7, 8, 9], &[4, 6, 7], &mut place),
        [8, 9]
    );
    assert_eq!(place, 1);
}

#[test]
fn does_not_go_back() {
    let spoken = [5, 6, 7, 5, 6, 8];
    assert_eq!(guess_tokens(&spoken, &[5, 6], &mut 1), [8]);
}

#[test]
fn has_no_guess_for_new_text() {
    assert!(guess_tokens(&[5, 6, 7], &[1], &mut 0).is_empty());
    assert!(guess_tokens(&[5, 6, 7], &[1, 2], &mut 0).is_empty());
    assert!(guess_tokens(&[], &[], &mut 0).is_empty());
}
