FROM docker.io/rust:1.101.0-trixie AS builder

# fluss-rs generates its RPC types from .proto files in its build script, so
# protoc has to be on the builder even though nothing needs it at runtime.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends protobuf-compiler \
    && rm --recursive --force /var/lib/apt/lists/*

WORKDIR /build
COPY Cargo.toml Cargo.lock ./
COPY src/ src/
RUN cargo build --locked --release

# Minimal image without shell or package manager
FROM gcr.io/distroless/cc-debian13:nonroot

COPY --from=builder /build/target/release/sensor-stream-publisher /usr/local/bin/sensor-stream-publisher

# Distroless nonroot user
USER 65532
ENTRYPOINT ["/usr/local/bin/sensor-stream-publisher"]
