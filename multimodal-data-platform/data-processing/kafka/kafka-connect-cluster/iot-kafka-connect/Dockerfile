FROM docker.io/alpine:3.25.1 AS builder
USER root:root
# renovate: datasource=maven depName=io.confluent:kafka-connect-avro-converter registryUrl=https://packages.confluent.io/maven/
ARG KAFKA_CONNECT_AVRO_CONVERTER_VERSION=8.4.2
# renovate: datasource=github-tags depName=confluentinc/kafka-connect-jdbc extractVersion=^v(?<version>.+)$
ARG KAFKA_CONNECT_JDBC_VERSION=10.9.10
RUN mkdir -p /opt/kafka/plugins/ \
    # apicurio-registry-distro-connect-converter
    # https://mvnrepository.com/artifact/io.apicurio/apicurio-registry-distro-connect-converter
    # && wget --no-verbose --output-document=apicurio-registry-distro-connect-converter.tar.gz https://repo1.maven.org/maven2/io/apicurio/apicurio-registry-distro-connect-converter/3.0.0.M3/apicurio-registry-distro-connect-converter-3.0.0.M3.tar.gz \
    # && mkdir -p /opt/kafka/plugins/apicurio-registry-distro-connect-converter/ \
    # && tar --extract --gzip --file=apicurio-registry-distro-connect-converter.tar.gz --directory=/opt/kafka/plugins/apicurio-registry-distro-connect-converter/ \
    # && rm -f apicurio-registry-distro-connect-converter.tar.gz \
    # kafka-connect-avro-converter
    # https://www.confluent.io/hub/confluentinc/kafka-connect-avro-converter
    && wget --no-verbose --output-document=kafka-connect-avro-converter.zip "https://d2p6pa21dvn84.cloudfront.net/api/plugins/confluentinc/kafka-connect-avro-converter/versions/${KAFKA_CONNECT_AVRO_CONVERTER_VERSION}/confluentinc-kafka-connect-avro-converter-${KAFKA_CONNECT_AVRO_CONVERTER_VERSION}.zip" \
    && mkdir -p /opt/kafka/plugins/kafka-connect-avro-converter/ \
    && unzip -q kafka-connect-avro-converter.zip -d /opt/kafka/plugins/kafka-connect-avro-converter/ \
    && rm -f kafka-connect-avro-converter.zip \
    # confluentinc-kafka-connect-jdbc
    # https://www.confluent.io/hub/confluentinc/kafka-connect-jdbc
    && wget --no-verbose --output-document=confluentinc-kafka-connect-jdbc.zip "https://d2p6pa21dvn84.cloudfront.net/api/plugins/confluentinc/kafka-connect-jdbc/versions/${KAFKA_CONNECT_JDBC_VERSION}/confluentinc-kafka-connect-jdbc-${KAFKA_CONNECT_JDBC_VERSION}.zip" \
    && mkdir -p /opt/kafka/plugins/confluentinc-kafka-connect-jdbc/ \
    && unzip -q confluentinc-kafka-connect-jdbc.zip -d /opt/kafka/plugins/confluentinc-kafka-connect-jdbc/ \
    && rm -f confluentinc-kafka-connect-jdbc.zip
USER 1001

FROM quay.io/strimzi/kafka:1.4.0-kafka-4.4.0
USER root:root
COPY --from=builder /opt/kafka/plugins/ /opt/kafka/plugins/
USER 1001
