FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY configs/default.yaml ./configs/default.yaml
COPY src/ ./src/
RUN python -m pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 mlinfra

USER mlinfra
ENTRYPOINT ["mlinfra"]
CMD ["--help"]
