FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    CHROME_NO_SANDBOX=true \
    TZ=Europe/Paris \
    LOOP=false \
    INTERVAL=30

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        chromium chromium-driver fonts-liberation tzdata ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install -r requirements.txt \
    && useradd --uid 1000 --create-home downloader \
    && install -d -o downloader -g downloader -m 700 /data /data/downloads

COPY conso_downloader.py .
COPY dockers/entrypoint.py .

USER downloader
WORKDIR /data
ENTRYPOINT ["python", "/app/entrypoint.py"]
