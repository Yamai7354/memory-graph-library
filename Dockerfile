FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml /app/pyproject.toml
COPY README.md /app/README.md
COPY MANIFEST.in /app/MANIFEST.in
COPY src /app/src
COPY ingestion /app/ingestion
COPY schemas /app/schemas
COPY seeds /app/seeds
COPY docs /app/docs

RUN pip install --no-cache-dir .

CMD ["mgl", "serve-api", "--host", "0.0.0.0", "--port", "8080"]
