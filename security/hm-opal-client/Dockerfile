FROM docker.io/permitio/opal-client:0.9.9
USER root
WORKDIR /opal

COPY ["requirements.txt", "./"]
RUN pip install --no-cache-dir --requirement=requirements.txt

COPY opal_fetcher_postgres/ opal_fetcher_postgres/
USER opal
