use std::env;
use std::process::Command;

use anyhow::{Result, ensure};

const SOLC_VERSION: &str = "0.9.0";

fn main() -> Result<()> {
    println!("cargo::rerun-if-changed=contracts");

    let mut solc = svm::version_binary(SOLC_VERSION);
    if !solc.exists() {
        solc = svm::blocking_install(&SOLC_VERSION.parse()?)?;
    }

    let status = Command::new(solc)
        .args(["--bin", "--optimize", "--overwrite", "--output-dir"])
        .arg(env::var("OUT_DIR")?)
        .args([
            "contracts/Crowdfunding.sol",
            "contracts/test/ReentrancyAttacker.sol",
        ])
        .status()?;
    ensure!(status.success(), "solc failed");
    Ok(())
}
