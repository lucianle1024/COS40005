FROM python:3.13-slim

ARG ZIRCOLITE_VERSION=4.9.0
ARG ZIRCOLITE_SHA256=50a5cd4c52c298bb32ed3b203eaae98d86ded9164ac269240415ddfef4a5ac02

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates curl p7zip-full unzip \
    && rm -rf /var/lib/apt/lists/*

RUN set -eux; \
    archive="Zircolite-${ZIRCOLITE_VERSION}-linux-x64.zip"; \
    curl -fsSL \
      "https://github.com/wagga40/Zircolite/releases/download/v${ZIRCOLITE_VERSION}/${archive}" \
      -o "/tmp/${archive}"; \
    echo "${ZIRCOLITE_SHA256}  /tmp/${archive}" | sha256sum -c -; \
    mkdir -p /app/data/pipeline; \
    unzip -q "/tmp/${archive}" -d /app/data/pipeline; \
    rm "/tmp/${archive}"

WORKDIR /app

COPY data/pipeline/requirements.txt /app/data/pipeline/requirements.txt
RUN python -m pip install --no-cache-dir -r /app/data/pipeline/requirements.txt

COPY data/pipeline/1_detect.py /app/data/pipeline/1_detect.py
COPY data/pipeline/2_extract.py /app/data/pipeline/2_extract.py
COPY data/pipeline/run_pipeline.sh /app/data/pipeline/run_pipeline.sh
COPY data/pipeline/encrypt.sh /app/data/pipeline/encrypt.sh

COPY data/pipeline/case_03_workflow.py /app/data/pipeline/case_03_workflow.py
COPY data/pipeline/case_03_source.py /app/data/pipeline/case_03_source.py
COPY data/pipeline/case_03_normalize.py /app/data/pipeline/case_03_normalize.py
COPY data/pipeline/case_03_selection.py /app/data/pipeline/case_03_selection.py
COPY data/pipeline/case_03_config.json /app/data/pipeline/case_03_config.json

ENV ZIRCOLITE_BIN=/app/data/pipeline/Zircolite-4.9.0-linux-x64/Zircolite
WORKDIR /app

RUN chmod +x "$ZIRCOLITE_BIN" \
    && chmod +x /app/data/pipeline/run_pipeline.sh /app/data/pipeline/encrypt.sh

ENTRYPOINT ["bash", "/app/data/pipeline/run_pipeline.sh"]