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

FROM docker.io/python:3.11.18-slim-trixie AS release
RUN apt-get update && \
    apt-get install --yes --no-install-recommends default-jre-headless && \
    rm -r -f /var/lib/apt/lists/*
WORKDIR /usr/src/app
# PyFlink needs a named user
RUN useradd --create-home --uid=65532 nonroot
COPY --from=builder /usr/src/app/.venv/lib/python3.11/site-packages/ /usr/local/lib/python3.11/site-packages/
RUN mkdir -p /app/lib
# renovate: datasource=maven depName=org.apache.flink:flink-sql-connector-pulsar
ARG FLINK_SQL_CONNECTOR_PULSAR_VERSION=4.2.0-1.20
# renovate: datasource=pypi depName=apache-flink
ARG FLINK_VERSION=1.20.6
ADD --chmod=644 https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-pulsar/${FLINK_SQL_CONNECTOR_PULSAR_VERSION}/flink-sql-connector-pulsar-${FLINK_SQL_CONNECTOR_PULSAR_VERSION}.jar /app/lib/
ADD --chmod=644 https://repo1.maven.org/maven2/org/apache/flink/flink-sql-avro/${FLINK_VERSION}/flink-sql-avro-${FLINK_VERSION}.jar /app/lib/
ENV CONNECTOR_JAR_PATH=/app/lib/flink-sql-connector-pulsar-${FLINK_SQL_CONNECTOR_PULSAR_VERSION}.jar \
    AVRO_JAR_PATH=/app/lib/flink-sql-avro-${FLINK_VERSION}.jar
COPY src/ src/
ENV JAVA_HOME=/usr/lib/jvm/default-java
USER 65532
CMD ["python", "src/main.py"]
