FROM docker.io/python:3.15.3-slim-trixie AS builder
COPY --from=docker.io/astral/uv:0.14.0 /uv /bin/
WORKDIR /usr/src/app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/venv
COPY ["pyproject.toml", "uv.lock", ".python-version", "./"]
RUN uv sync --frozen --no-dev

FROM docker.io/python:3.15.3-slim-trixie AS release
WORKDIR /usr/src/app
ENV MPLCONFIGDIR=/tmp/matplotlib \
    PATH="/venv/bin:$PATH"
RUN useradd --uid=65532 nonroot
COPY --from=builder /venv/ /venv/
COPY src/ src/
USER 65532
