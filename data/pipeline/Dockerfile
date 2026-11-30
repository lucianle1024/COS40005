FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends p7zip-full unzip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY data/pipeline/requirements.txt /app/data/pipeline/requirements.txt
RUN python -m pip install --no-cache-dir -r /app/data/pipeline/requirements.txt

COPY data/pipeline/1_detect.py /app/data/pipeline/1_detect.py
COPY data/pipeline/2_extract.py /app/data/pipeline/2_extract.py
COPY data/pipeline/run_pipeline.sh /app/data/pipeline/run_pipeline.sh
COPY data/pipeline/encrypt.sh /app/data/pipeline/encrypt.sh
COPY data/pipeline/Zircolite-4.9.0-linux-x64/ /app/data/pipeline/Zircolite-4.9.0-linux-x64/

ENV ZIRCOLITE_BIN=/app/data/pipeline/Zircolite-4.9.0-linux-x64/Zircolite
WORKDIR /app

RUN chmod +x "$ZIRCOLITE_BIN" \
    && chmod +x /app/data/pipeline/run_pipeline.sh /app/data/pipeline/encrypt.sh

ENTRYPOINT ["bash", "/app/data/pipeline/run_pipeline.sh"]