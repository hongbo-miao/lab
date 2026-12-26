FROM docker.io/node:26.15.1-trixie-slim AS base
WORKDIR /usr/src/app

FROM base AS app-builder
COPY ["app/package.json", "app/package-lock.json", "app/.npmrc", "./"]
RUN npm ci
COPY app ./
RUN npm run build

FROM base AS server-builder
COPY ["server/package.json", "server/package-lock.json", "server/.npmrc", "./"]
RUN npm ci
COPY server ./
COPY --from=app-builder /usr/src/app/dist ./public
RUN npm run build \
  && npm prune --omit=dev

# Minimal image without shell or package manager
FROM gcr.io/distroless/nodejs26-debian13:nonroot AS release
WORKDIR /usr/src/app
ENV NODE_ENV=production
COPY --from=server-builder /usr/src/app/public ./public
COPY --from=server-builder /usr/src/app/build ./build
COPY --from=server-builder /usr/src/app/node_modules ./node_modules
COPY --from=server-builder /usr/src/app/package.json ./
EXPOSE 58136
# Distroless nonroot user
USER 65532
CMD ["build/src/index.js"]
