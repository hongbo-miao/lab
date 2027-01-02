#!/usr/bin/env bash
# Run the compute benchmarks on an NVIDIA GPU VM (Ubuntu 24.04 with CUDA), from a copy of
# agent/agentic-physical-ai-analytics at ~/agentic-physical-ai-analytics: SVT-AV1 on the CPUs against
# NVENC on the GPU, and phase embeddings end to end on CPU against CUDA.
set -e -u -o pipefail

sudo apt-get update
sudo apt-get install --yes --no-install-recommends bc gcc pkg-config python3-dev time xz-utils
# A shared FFmpeg 8.1 build with both SVT-AV1 and NVENC, for the ffmpeg CLI
mkdir -p ~/ffmpeg
curl --silent --fail --show-error --location --proto '=https' \
  https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n8.1-latest-linux64-gpl-shared-8.1.tar.xz |
  tar --extract --xz --file=- --directory="${HOME}/ffmpeg" --strip-components=1
export PATH="${HOME}/ffmpeg/bin:${HOME}/.local/bin:${HOME}/.cargo/bin:${PATH}"
export LD_LIBRARY_PATH="${HOME}/ffmpeg/lib"
command -v uv > /dev/null || curl --silent --fail --show-error --location --proto '=https' https://astral.sh/uv/install.sh | sh
command -v cargo > /dev/null || curl --silent --fail --show-error --location --proto '=https' https://sh.rustup.rs | sh -s -- -y

cd ~/agentic-physical-ai-analytics/dagster-workflows/store-build
uv sync --frozen
uv pip uninstall onnxruntime
uv pip install "onnxruntime-gpu[cuda,cudnn]==$(grep --only-matching --perl-regexp '"onnxruntime==\K[^"]+' pyproject.toml)"
uv run --no-sync python -c "import onnxruntime as o; assert 'CUDAExecutionProvider' in o.get_available_providers()"
export PYTHONPATH=src

# Download the dataset, then encode it with each encoder through the ffmpeg CLI
uv run --no-sync python benchmarks/video_compute.py embed --dataset=data --images=32 > /dev/null 2>&1
for encoder in libsvtav1 av1_nvenc; do
  bash benchmarks/encode-with-ffmpeg.sh data "${encoder}" "$(nproc)" | tee -a results.jsonl
done

# AV1 copies with a keyframe every second, like the Recording clips, then embed end to end
mkdir -p av1
find data -name '*.mp4' | sort | while read -r video; do
  ffmpeg -v error -nostdin -y -i "${video}" -an -c:v libsvtav1 -crf 30 -preset 8 -g 1000 \
    -force_key_frames 'expr:gte(t,n_forced*1)' "av1/$(echo "${video}" | md5sum | cut -c1-12).mp4"
done
uv run --no-sync python benchmarks/video_compute.py embed-pipeline --videos=av1 --workers="$(nproc)" \
  2> embed-pipeline.log | tee -a results.jsonl
