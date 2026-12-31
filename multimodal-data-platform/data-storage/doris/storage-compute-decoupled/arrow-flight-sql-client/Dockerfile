FROM docker.io/rust:1.100.1-slim-trixie AS builder
WORKDIR /build
COPY Cargo.toml Cargo.lock ./
COPY src/ src/
RUN cargo build --locked --release

FROM docker.io/debian:trixie-slim AS release
COPY --from=builder /build/target/release/arrow-flight-sql-client /usr/local/bin/arrow-flight-sql-client
USER 65532
CMD ["sleep", "infinity"]
