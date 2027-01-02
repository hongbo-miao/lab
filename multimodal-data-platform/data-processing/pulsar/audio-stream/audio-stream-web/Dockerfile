FROM docker.io/node:26.15.1-trixie-slim AS builder
WORKDIR /app
COPY --from=ghcr.io/pnpm/pnpm:12.31.0 /opt/pnpm/pnpm /usr/local/bin/
COPY audio-stream-web/package.json audio-stream-web/pnpm-lock.yaml audio-stream-web/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY audio-stream-web/ .
RUN pnpm run build

FROM docker.io/caddy:2.11.9-alpine AS caddy

# Minimal image without shell or package manager
FROM gcr.io/distroless/static-debian13:nonroot AS release
COPY --from=caddy /usr/bin/caddy /usr/bin/caddy
COPY --from=builder /app/dist /usr/share/caddy
COPY audio-stream-web/Caddyfile /etc/caddy/Caddyfile
EXPOSE 80
# Distroless nonroot user
USER 65532
CMD ["caddy", "run", "--config=/etc/caddy/Caddyfile"]
