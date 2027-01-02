FROM docker.io/node:26.15.1-trixie-slim AS base
WORKDIR /usr/src/app

FROM base AS builder
COPY --from=ghcr.io/pnpm/pnpm:12.31.0 /opt/pnpm/pnpm /usr/local/bin/
COPY ["package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml", "./"]
RUN pnpm install --frozen-lockfile
COPY . ./
RUN pnpm run build \
    && pnpm prune --prod

# Minimal image without shell or package manager
FROM gcr.io/distroless/nodejs26-debian13:nonroot AS release
WORKDIR /usr/src/app
ENV NODE_ENV=production
COPY --from=builder /usr/src/app/build ./build
COPY --from=builder /usr/src/app/node_modules ./node_modules
COPY --from=builder /usr/src/app/package.json ./
EXPOSE 58136
# Distroless nonroot user
USER 65532
CMD ["build/src/index.js"]
