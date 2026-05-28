FROM python:3.12-slim@sha256:090ba77e2958f6af52a5341f788b50b032dd4ca28377d2893dcf1ecbdfdfe203 AS builder

WORKDIR /build

RUN pip install --no-cache-dir uv==0.4.25

COPY pyproject.toml .

# Install only production deps — no dev extras, no test tools
RUN uv pip install --system --no-cache \
    "fastapi>=0.115.0" \
    "uvicorn[standard]>=0.30.0" \
    "pydantic>=2.8.0" \
    "pydantic-settings>=2.4.0" \
    "langchain>=0.3.0" \
    "langchain-openai>=0.2.0" \
    "langchain-postgres>=0.0.17" \
    "langchain-huggingface>=0.1.0" \
    "langchain-text-splitters>=0.3.0" \
    "langchain-community>=0.3.0" \
    "pgvector>=0.3.0" \
    "psycopg[binary]>=3.2.0" \
    "sqlalchemy[asyncio]>=2.0.0" \
    "asyncpg>=0.30.0" \
    "sentence-transformers>=3.1.0" \
    "pypdf>=4.3.0" \
    "structlog>=24.4.0" \
    "slowapi>=0.1.9" \
    "httpx>=0.27.0" \
    "tenacity>=9.0.0"

FROM python:3.12-slim@sha256:090ba77e2958f6af52a5341f788b50b032dd4ca28377d2893dcf1ecbdfdfe203 AS runtime

RUN addgroup --system appgroup \
    && adduser --system --ingroup appgroup --no-create-home appuser

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn

COPY app/ ./app/

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
