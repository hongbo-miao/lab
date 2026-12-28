FROM docker.io/sbtscala/scala-sbt:eclipse-temurin-21.0.13_9_2.x AS builder
WORKDIR /usr/src/app/
COPY .jvmopts ./
COPY build.sbt ./
COPY project/build.properties project/plugins.sbt ./project/
COPY src/ ./src/
RUN sbt compile assembly

FROM docker.io/apache/spark:4.3.0-scala2.13-java21-python3-ubuntu
WORKDIR /opt/spark/work-dir
COPY --from=builder /usr/src/app/target/out/jvm/scala-*/findretiredpeople/FindRetiredPeople-assembly-1.0.jar /opt/spark/work-dir/
USER 185
