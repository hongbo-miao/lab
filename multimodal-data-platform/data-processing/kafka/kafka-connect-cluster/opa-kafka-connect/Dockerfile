FROM docker.io/alpine:3.25.1 AS builder
USER root:root
# renovate: datasource=maven depName=io.debezium:debezium-connector-postgres
ARG DEBEZIUM_CONNECTOR_POSTGRES_VERSION=3.8.0.Final
# renovate: datasource=github-tags depName=confluentinc/kafka-connect-elasticsearch extractVersion=^v(?<version>.+)$
ARG KAFKA_CONNECT_ELASTICSEARCH_VERSION=16.0.1
# renovate: datasource=github-tags depName=Aiven-Open/http-connector-for-apache-kafka extractVersion=^v(?<version>.+)$
ARG HTTP_CONNECTOR_VERSION=0.9.0
RUN mkdir -p /opt/kafka/plugins/ \
    # debezium-connector-postgres
    # https://mvnrepository.com/artifact/io.debezium/debezium-connector-postgres \
    && wget --no-verbose --output-document=debezium-connector-postgres.tar.gz "https://repo1.maven.org/maven2/io/debezium/debezium-connector-postgres/${DEBEZIUM_CONNECTOR_POSTGRES_VERSION}/debezium-connector-postgres-${DEBEZIUM_CONNECTOR_POSTGRES_VERSION}-plugin.tar.gz" \
    && tar --extract --gzip --file=debezium-connector-postgres.tar.gz --directory=/opt/kafka/plugins/ \
    && rm -f debezium-connector-postgres.tar.gz \
    # confluentinc-kafka-connect-elasticsearch
    # https://www.confluent.io/hub/confluentinc/kafka-connect-elasticsearch
    && wget --no-verbose --output-document=confluentinc-kafka-connect-elasticsearch.zip "https://d2p6pa21dvn84.cloudfront.net/api/plugins/confluentinc/kafka-connect-elasticsearch/versions/${KAFKA_CONNECT_ELASTICSEARCH_VERSION}/confluentinc-kafka-connect-elasticsearch-${KAFKA_CONNECT_ELASTICSEARCH_VERSION}.zip" \
    && mkdir -p /opt/kafka/plugins/confluentinc-kafka-connect-elasticsearch/ \
    && unzip -q confluentinc-kafka-connect-elasticsearch.zip -d /opt/kafka/plugins/confluentinc-kafka-connect-elasticsearch/ \
    && rm -f confluentinc-kafka-connect-elasticsearch.zip \
    # http-connector-for-apache-kafka
    # https://github.com/aiven/http-connector-for-apache-kafka
    && wget --no-verbose --output-document=http-connector-for-apache-kafka.zip "https://github.com/Aiven-Open/http-connector-for-apache-kafka/releases/download/v${HTTP_CONNECTOR_VERSION}/http-connector-for-apache-kafka-${HTTP_CONNECTOR_VERSION}.zip" \
    && mkdir -p /opt/kafka/plugins/http-connector-for-apache-kafka/ \
    && unzip -q http-connector-for-apache-kafka.zip -d /opt/kafka/plugins/http-connector-for-apache-kafka/ \
    && rm -f http-connector-for-apache-kafka.zip
USER 1001

FROM quay.io/strimzi/kafka:1.4.0-kafka-4.4.0
COPY --from=builder /opt/kafka/plugins/ /opt/kafka/plugins/
