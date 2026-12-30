use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::Path;
use std::time::Duration;

use anyhow::{Context, Result, ensure};
use sha2::{Digest, Sha256};
use ureq::Agent;
use ureq::tls::{RootCerts, TlsConfig};

use crate::shared::speech_model::constants::speech_model::{
    SPEECH_MODEL_BYTES, SPEECH_MODEL_SHA256, SPEECH_MODEL_URL,
};

const BUFFER_BYTES: usize = 1024 * 1024;
const NETWORK_TIMEOUT: Duration = Duration::from_secs(30);

pub fn download_speech_model(path: &Path, on_progress: impl FnMut(f64)) -> Result<()> {
    let tls_config = TlsConfig::builder()
        .root_certs(RootCerts::PlatformVerifier)
        .build();
    let agent = Agent::from(
        Agent::config_builder()
            .tls_config(tls_config)
            .timeout_connect(Some(NETWORK_TIMEOUT))
            .timeout_recv_response(Some(NETWORK_TIMEOUT))
            .timeout_per_read(Some(NETWORK_TIMEOUT))
            .build(),
    );
    let response = agent
        .get(SPEECH_MODEL_URL)
        .call()
        .context("Failed to download the speech model")?;
    save_verified(
        response.into_body().into_reader(),
        path,
        SPEECH_MODEL_BYTES,
        SPEECH_MODEL_SHA256,
        on_progress,
    )
}

fn save_verified(
    mut reader: impl Read,
    path: &Path,
    expected_bytes: u64,
    expected_sha256: &str,
    mut on_progress: impl FnMut(f64),
) -> Result<()> {
    fs::create_dir_all(path.parent().context("The model path has no folder")?)?;
    let partial_path = path.with_extension("part");
    let mut file = File::create(&partial_path)?;
    let mut hasher = Sha256::new();
    let mut buffer = vec![0; BUFFER_BYTES];
    let mut saved_bytes = 0;
    let mut last_percent = None;
    loop {
        let count = reader
            .read(&mut buffer)
            .context("The download was interrupted")?;
        if count == 0 {
            break;
        }
        file.write_all(&buffer[..count])?;
        hasher.update(&buffer[..count]);
        saved_bytes += count as u64;
        let percent = saved_bytes * 100 / expected_bytes;
        if last_percent != Some(percent) {
            last_percent = Some(percent);
            on_progress(saved_bytes as f64 / expected_bytes as f64);
        }
    }
    let sha256 = hasher
        .finalize()
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    ensure!(
        sha256 == expected_sha256,
        "The downloaded speech model is damaged, please try again"
    );
    file.sync_all()?;
    fs::rename(&partial_path, path)?;
    Ok(())
}

#[cfg(test)]
#[path = "download_speech_model_test.rs"]
mod tests;
