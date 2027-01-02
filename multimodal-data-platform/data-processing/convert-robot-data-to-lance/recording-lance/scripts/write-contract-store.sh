#!/usr/bin/env bash
# Write a Recording store with every converter's sample, for the Rust contract test:
#   scripts/write-contract-store.sh <store folder>
#   RECORDING_LANCE_CONTRACT_STORE=<store folder> cargo test --workspace --all-features
set -e -u -o pipefail

store="$(mkdir -p "$1" && cd "$1" && pwd)"
converters="$(cd "$(dirname "$0")/../.." && pwd)"

convert() {
  local project="$1"
  shift
  (
    cd "${converters}/${project}"
    uv sync --frozen --quiet
    uv run --frozen uvtask generate-sample
    uv run --frozen python src/main.py --output-dir="${store}" --origin=simulation "$@"
  )
}

# Each sample gets its own session ID; the MCAP and RRD samples share the file name "sample"
convert convert-lerobot-to-lance --input=data/sample-lerobot --session-id=contract/lerobot
convert convert-mcap-to-lance --input=data/sample.mcap --session-id=contract/mcap
convert convert-rrd-to-lance --input=data/sample.rrd --timeline=sensor_time --session-id=contract/rrd
