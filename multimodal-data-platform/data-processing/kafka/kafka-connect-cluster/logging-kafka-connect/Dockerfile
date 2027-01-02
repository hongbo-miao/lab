FROM docker.io/alpine:3.25.1 AS builder
USER root:root
# renovate: datasource=github-tags depName=confluentinc/kafka-connect-elasticsearch extractVersion=^v(?<version>.+)$
ARG KAFKA_CONNECT_ELASTICSEARCH_VERSION=16.0.1
RUN mkdir -p /opt/kafka/plugins/ \
    # confluentinc-kafka-connect-elasticsearch
    # https://www.confluent.io/hub/confluentinc/kafka-connect-elasticsearch
    && wget --no-verbose --output-document=confluentinc-kafka-connect-elasticsearch.zip "https://d2p6pa21dvn84.cloudfront.net/api/plugins/confluentinc/kafka-connect-elasticsearch/versions/${KAFKA_CONNECT_ELASTICSEARCH_VERSION}/confluentinc-kafka-connect-elasticsearch-${KAFKA_CONNECT_ELASTICSEARCH_VERSION}.zip" \
    && mkdir -p /opt/kafka/plugins/confluentinc-kafka-connect-elasticsearch/ \
    && unzip -q confluentinc-kafka-connect-elasticsearch.zip -d /opt/kafka/plugins/confluentinc-kafka-connect-elasticsearch/ \
    && rm -f confluentinc-kafka-connect-elasticsearch.zip
USER 1001

FROM quay.io/strimzi/kafka:1.4.0-kafka-4.4.0
COPY --from=builder /opt/kafka/plugins/ /opt/kafka/plugins/
