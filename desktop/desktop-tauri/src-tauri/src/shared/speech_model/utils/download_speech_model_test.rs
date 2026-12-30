use anyhow::Result;

use super::save_verified;

const HELLO_SHA256: &str = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824";

#[test]
fn saves_a_complete_download() -> Result<()> {
    let folder = tempfile::tempdir()?;
    let path = folder.path().join("models/model.gguf");
    let mut progress = Vec::new();
    save_verified(&b"hello"[..], &path, 5, HELLO_SHA256, |value| {
        progress.push(value);
    })?;
    assert_eq!(std::fs::read(path)?, b"hello");
    assert_eq!(progress, [1.0]);
    Ok(())
}

#[test]
fn rejects_a_damaged_download() -> Result<()> {
    let folder = tempfile::tempdir()?;
    let path = folder.path().join("model.gguf");
    assert!(save_verified(&b"hell"[..], &path, 5, HELLO_SHA256, |_| {}).is_err());
    assert!(!path.exists());
    Ok(())
}
