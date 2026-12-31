FROM docker.io/permitio/opal-client:0.10.0
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/
USER root
WORKDIR /opal

COPY ["pyproject.toml", "./"]
# `uv sync` would replace packages that the OPAL image ships
RUN uv pip install --no-cache --python=/opt/venv --requirements=pyproject.toml

COPY opal_fetcher_postgres/ opal_fetcher_postgres/
USER opal
