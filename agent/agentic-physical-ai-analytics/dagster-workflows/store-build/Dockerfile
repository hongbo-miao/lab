# recording-lance, the Recording layer's library, has a Rust core that maturin builds from source
FROM docker.io/rust:1.101-slim-trixie AS rust

FROM docker.io/python:3.14.11-slim-trixie AS builder
COPY --from=docker.io/astral/uv:0.14.0 /uv /uvx /bin/
COPY --from=rust /usr/local/cargo /usr/local/cargo
COPY --from=rust /usr/local/rustup /usr/local/rustup
ENV PATH=/usr/local/cargo/bin:$PATH \
    CARGO_HOME=/usr/local/cargo \
    RUSTUP_HOME=/usr/local/rustup
RUN apt-get update \
    && apt-get install --yes --no-install-recommends gcc libc6-dev \
    && rm -r -f /var/lib/apt/lists/*
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    # Target the system Python environment
    UV_PROJECT_ENVIRONMENT=/usr/local
# The project's folder layout, so the recording-lance path dependency resolves. The
# recording-lance build context is the project's recording-lance folder.
# hadolint ignore=DL3022
COPY --from=recording-lance . /opt/recording-lance/
WORKDIR /opt/dagster-workflows/store-build
COPY ["pyproject.toml", "uv.lock", ".python-version", "./"]
RUN uv sync --frozen --no-dev --no-editable

FROM docker.io/python:3.14.11-slim-trixie AS release
# The same image runs Ray head and worker pods; KubeRay's health probes call wget
RUN apt-get update \
    && apt-get install --yes --no-install-recommends wget \
    && rm -r -f /var/lib/apt/lists/*
WORKDIR /opt/store-build
COPY --from=builder /usr/local/lib/python3.14/site-packages/ /usr/local/lib/python3.14/site-packages/
# The dagster CLI runs the gRPC code server and each launched run
COPY --from=builder /usr/local/bin/ /usr/local/bin/
COPY ["src/", "/opt/store-build/src/"]
# Seed configs; the metadata/experiments asset adds those the metadata database lacks
COPY ["experiments/", "/opt/store-build/experiments/"]
