FROM docker.io/debian:trixie-slim

RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        ca-certificates curl \
        build-essential pkg-config \
        libsoapysdr-dev \
        libclang-dev \
        cmake \
        protobuf-compiler \
    && rm --recursive --force /var/lib/apt/lists/*

ENV RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/cargo/bin:$PATH
# renovate: datasource=rust-version depName=rust
ARG RUST_VERSION=nightly-2026-12-28
RUN curl --silent --show-error --fail https://sh.rustup.rs | sh -s -- -y --profile=minimal --default-toolchain="${RUST_VERSION}"

WORKDIR /src
