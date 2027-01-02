ARG RUST_VERSION=1.100

FROM docker.io/rust:${RUST_VERSION}-trixie AS builder
# The build context is the project folder, for the recording-lance path dependency
WORKDIR /build
COPY ["recording-lance/", "recording-lance/"]
COPY ["rerun-exporter/", "rerun-exporter/"]
WORKDIR /build/rerun-exporter
# The caches keep the bundled DuckDB, Rerun and lance builds between image builds
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/build/rerun-exporter/target \
    cargo build --locked --release \
    && cp target/release/agentic-physical-ai-analytics-rerun-exporter /usr/local/bin/

# The rerun CLI runs the Rerun web viewer from this image, at the same version as the rerun crate
# the exporter writes recordings with
FROM docker.io/debian:trixie-slim AS rerun-cli
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ARG TARGETARCH
ARG RERUN_VERSION=0.47.0
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ca-certificates curl \
    && rm -r -f /var/lib/apt/lists/*
RUN case "${TARGETARCH}" in \
        amd64) target=x86_64-unknown-linux-gnu; sha256=cbdfdab4ddb85840f9108577dfbf2cea86429667f6237fa8c45ff9b9b1b3098d ;; \
        arm64) target=aarch64-unknown-linux-gnu; sha256=b97b7e51e5882135d7f92058f809d0854ddf149a3cdc9dfee234158761342ce0 ;; \
        *) echo "Unsupported architecture ${TARGETARCH}" && exit 1 ;; \
    esac \
    && curl --silent --fail --show-error --location --proto '=https' --output /usr/local/bin/rerun \
        "https://github.com/rerun-io/rerun/releases/download/${RERUN_VERSION}/rerun-cli-${RERUN_VERSION}-${target}" \
    && echo "${sha256}  /usr/local/bin/rerun" | sha256sum --check \
    && chmod +x /usr/local/bin/rerun

FROM docker.io/debian:trixie-slim
# CA certificates for DuckDB's extension download; ffmpeg to join video clips
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ca-certificates ffmpeg \
    && rm -r -f /var/lib/apt/lists/*
COPY --from=rerun-cli /usr/local/bin/rerun /usr/local/bin/rerun
COPY --from=builder /usr/local/bin/agentic-physical-ai-analytics-rerun-exporter /usr/local/bin/agentic-physical-ai-analytics-rerun-exporter
# Install the lance extension into the image, so starting needs no download
RUN ["/usr/local/bin/agentic-physical-ai-analytics-rerun-exporter", "--install-extensions"]
EXPOSE 8090
ENTRYPOINT ["/usr/local/bin/agentic-physical-ai-analytics-rerun-exporter"]
