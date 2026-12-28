ARG RUST_VERSION=1.100

FROM docker.io/rust:${RUST_VERSION}-trixie AS builder
WORKDIR /build
COPY Cargo.toml Cargo.lock ./
COPY src/ src/
# The caches keep the bundled DuckDB build between image builds
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/build/target \
    cargo build --locked --release \
    && cp target/release/agentic-physical-ai-analytics-mcp-server /usr/local/bin/

FROM docker.io/debian:trixie-slim AS fonts
RUN apt-get update \
    && apt-get install --yes --no-install-recommends fonts-dejavu-core \
    && rm --recursive --force /var/lib/apt/lists/*

# Minimal image without shell or package manager
FROM gcr.io/distroless/cc-debian13:nonroot
# For chart text
COPY --from=fonts /usr/share/fonts/truetype/dejavu/ /usr/share/fonts/truetype/dejavu/
COPY --from=builder /usr/local/bin/agentic-physical-ai-analytics-mcp-server /usr/local/bin/agentic-physical-ai-analytics-mcp-server
# Distroless nonroot user
USER 65532
# Install the lance extension into the image, so starting needs no download
RUN ["/usr/local/bin/agentic-physical-ai-analytics-mcp-server", "--install-extensions"]
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/agentic-physical-ai-analytics-mcp-server"]
