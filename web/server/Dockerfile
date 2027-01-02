FROM docker.io/node:26.15.1-trixie-slim AS app-builder
WORKDIR /usr/src/app
COPY --from=ghcr.io/pnpm/pnpm:12.31.0 /opt/pnpm/pnpm /usr/local/bin/
COPY ["app/package.json", "app/pnpm-lock.yaml", "app/pnpm-workspace.yaml", "./"]
RUN pnpm install --frozen-lockfile
COPY app ./
RUN pnpm run build

FROM docker.io/rust:1.101.0-slim-trixie AS server-builder
WORKDIR /usr/src/app
COPY server/Cargo.toml server/Cargo.lock ./
COPY server/src/ src/
ARG GIT_COMMIT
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
