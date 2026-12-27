ARG RUST_VERSION=1.100

FROM docker.io/rust:${RUST_VERSION}-trixie AS builder
WORKDIR /build
COPY . .
# The caches keep the bundled DuckDB build between image builds
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/build/target \
    cargo build --locked --release \
    && cp target/release/agentic-physical-ai-analytics-mcp-server /usr/local/bin/

FROM docker.io/debian:trixie-slim
# CA certificates for DuckDB's extension download; DejaVu fonts for chart text
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ca-certificates fonts-dejavu-core \
    && rm --recursive --force /var/lib/apt/lists/*
COPY --from=builder /usr/local/bin/agentic-physical-ai-analytics-mcp-server /usr/local/bin/agentic-physical-ai-analytics-mcp-server
# Install the lance extension into the image, so starting needs no download
RUN ["/usr/local/bin/agentic-physical-ai-analytics-mcp-server", "--install-extensions"]
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/agentic-physical-ai-analytics-mcp-server"]
