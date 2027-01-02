FROM docker.io/ubuntu:resolute AS builder
WORKDIR /usr/src/app
# https://pgbackrest.org/user-guide.html
RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        gcc \
        libbz2-dev \
        liblz4-dev \
        libpq-dev \
        libssl-dev \
        libxml2-dev \
        libzstd-dev \
        meson \
        pkg-config \
        python3-yaml \
        zlib1g-dev \
    && rm -r -f /var/lib/apt/lists/*
# renovate: datasource=github-tags depName=pgbackrest/pgbackrest versioning=loose extractVersion=^release/(?<version>.+)$
ARG PGBACKREST_VERSION=2.60.2
ADD https://github.com/pgbackrest/pgbackrest/archive/release/${PGBACKREST_VERSION}.tar.gz pgbackrest.tar.gz
RUN tar --extract --gzip --file=pgbackrest.tar.gz --directory=. --strip-components=1 \
    && meson setup /build \
    && ninja -C /build

FROM docker.io/ubuntu:resolute AS release
RUN apt-get update \
    && apt-get install --yes --no-install-recommends \
        ca-certificates \
        libbz2-1.0 \
        liblz4-1 \
        libpq5 \
        libssl3t64 \
        libxml2-16 \
        libzstd1 \
        zlib1g \
    && rm -r -f /var/lib/apt/lists/*
COPY --from=builder /build/src/pgbackrest /usr/bin/pgbackrest
USER 65532
