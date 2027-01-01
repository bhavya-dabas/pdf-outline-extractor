FROM python:3.14-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md ./
COPY pdf_outline ./pdf_outline
RUN pip install --no-cache-dir .

USER nobody
ENTRYPOINT ["pdf-outline"]
