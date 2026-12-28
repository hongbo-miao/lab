FROM docker.io/python:3.14.7-slim-trixie AS builder
COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /uvx /bin/
WORKDIR /opt/store-maintenance
ENV UV_COMPILE_BYTECODE=1 \
  UV_LINK_MODE=copy \
  # Target the system Python environment
  UV_PROJECT_ENVIRONMENT=/usr/local
COPY ["pyproject.toml", "uv.lock", ".python-version", "./"]
RUN uv sync --frozen --no-dev

FROM docker.io/python:3.14.7-slim-trixie AS release
WORKDIR /opt/store-maintenance
COPY --from=builder /usr/local/lib/python3.14/site-packages/ /usr/local/lib/python3.14/site-packages/
# The dagster CLI runs the gRPC code server and each launched run
COPY --from=builder /usr/local/bin/ /usr/local/bin/
COPY ["src/", "/opt/store-maintenance/src/"]
