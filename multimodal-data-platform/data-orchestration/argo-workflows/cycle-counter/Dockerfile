FROM docker.io/rust:1.100.1-trixie AS builder
WORKDIR /usr/src/app
COPY Cargo.toml Cargo.lock ./
COPY src/ src/
RUN cargo build --locked --release

FROM gcr.io/distroless/cc-debian13:nonroot
COPY --from=builder /usr/src/app/target/release/cycle-counter /usr/local/bin/cycle-counter
USER 65532
ENTRYPOINT ["/usr/local/bin/cycle-counter"]
