FROM docker.io/python:3.11.18-slim-trixie AS builder
COPY --from=docker.io/astral/uv:0.14.0 /uv /uvx /bin/
WORKDIR /usr/src/app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy
RUN apt-get update && \
    apt-get install --yes --no-install-recommends build-essential default-jdk-headless && \
    rm -r -f /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/default-java
COPY ["pyproject.toml", "uv.lock", ".python-version", "./"]
RUN uv sync --frozen --no-dev --no-editable

FROM docker.io/flink:1.20.6-java11 AS release
RUN apt-get update && \
    apt-get install --yes --no-install-recommends curl python3-setuptools python3.11 && \
    update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 && \
    rm -r -f /var/lib/apt/lists/*
COPY --from=builder /usr/src/app/.venv/lib/python3.11/site-packages/ /usr/local/lib/python3.11/site-packages/
ENV PYTHONPATH=/usr/local/lib/python3.11/site-packages
# renovate: datasource=maven depName=org.apache.flink:flink-sql-connector-pulsar
ARG FLINK_SQL_CONNECTOR_PULSAR_VERSION=4.2.0-1.20
# renovate: datasource=pypi depName=apache-flink
ARG FLINK_VERSION=1.20.6
RUN curl --silent --fail --show-error --location --proto '=https' \
    --output "/opt/flink/lib/flink-sql-connector-pulsar-${FLINK_SQL_CONNECTOR_PULSAR_VERSION}.jar" \
    "https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-pulsar/${FLINK_SQL_CONNECTOR_PULSAR_VERSION}/flink-sql-connector-pulsar-${FLINK_SQL_CONNECTOR_PULSAR_VERSION}.jar" && \
    curl --silent --fail --show-error --location --proto '=https' \
    --output "/opt/flink/lib/flink-sql-avro-${FLINK_VERSION}.jar" \
    "https://repo1.maven.org/maven2/org/apache/flink/flink-sql-avro/${FLINK_VERSION}/flink-sql-avro-${FLINK_VERSION}.jar"
COPY src/ /app/src/
