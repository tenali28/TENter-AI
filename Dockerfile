
# syntax=docker/dockerfile:1

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TESSERACT_CMD=/usr/bin/tesseract

WORKDIR /app

# Install the system dependencies required by OCR and ML libraries.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies using a persistent Docker cache.
COPY requirements.txt .

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --disable-pip-version-check --upgrade pip \
    && pip install --disable-pip-version-check -r requirements.txt

# Copy application source and deployment assets.
COPY . .

EXPOSE 10000

CMD ["sh", "-c", "uvicorn backend.api.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
