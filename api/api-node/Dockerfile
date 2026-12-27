FROM docker.io/node:26.15.1-trixie-slim AS base
WORKDIR /usr/src/app

FROM base AS builder
COPY ["package.json", "package-lock.json", ".npmrc", "./"]
RUN npm ci
COPY . ./
RUN npm run build \
  && npm prune --omit=dev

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
