FROM docker.io/node:26.15.1-trixie-slim AS app-builder
WORKDIR /usr/src/app
COPY ["app/package.json", "app/package-lock.json", "app/.npmrc", "./"]
RUN npm ci
COPY app ./
RUN npm run build

FROM docker.io/rust:1.100.0-slim-trixie AS server-builder
WORKDIR /usr/src/app
COPY server/Cargo.toml server/Cargo.lock ./
COPY server/src/ src/
RUN cargo build --locked --release

# Minimal image without shell or package manager
FROM gcr.io/distroless/cc-debian13:nonroot AS release
WORKDIR /usr/src/app
COPY --from=app-builder /usr/src/app/dist ./public
COPY --from=server-builder /usr/src/app/target/release/web-server ./
EXPOSE 58136
# Distroless nonroot user
USER 65532
CMD ["./web-server"]
