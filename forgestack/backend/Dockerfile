FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependencies first for layer caching. Dev extras (pytest, ruff) are included so the
# Definition of Done can run `pytest` inside the container on the internal network.
COPY pyproject.toml ./
RUN pip install uv && uv pip install --system --no-cache -r pyproject.toml --extra dev

COPY . .
RUN useradd --system --uid 10001 --no-create-home forgestack && chown -R forgestack /app
USER forgestack

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)"

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
