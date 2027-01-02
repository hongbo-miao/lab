FROM docker.io/debian:trixie-slim
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        curl \
        libclang-dev \
        libsoapysdr-dev \
        pkg-config \
        protobuf-compiler \
    && rm -r -f /var/lib/apt/lists/*

ENV RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/cargo/bin:$PATH
# renovate: datasource=rust-version depName=rust
ARG RUST_VERSION=nightly-2026-12-28
RUN curl --silent --fail --show-error --location --proto '=https' https://sh.rustup.rs | sh -s -- -y --profile=minimal --default-toolchain="${RUST_VERSION}"

WORKDIR /src
