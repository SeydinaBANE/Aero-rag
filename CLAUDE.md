# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

RAG API that answers natural-language questions about aviation regulations (EASA, FAA, NOTAM) with cited answers. Built with FastAPI + pgvector + LangChain, using **OpenRouter** as the LLM provider.

## Commands

```bash
make setup          # create .venv, install deps + pre-commit hooks (uses uv)
make docker-up      # start Postgres/pgvector (infra/docker-compose.yml)
make docker-down    # stop and remove volumes
make seed           # run scripts/seed_db.py against the local DB
make run            # start FastAPI with --reload on :8000
make lint           # run all pre-commit hooks on every file
make test           # pytest with coverage (80% gate — fails below)
make audit          # pip-audit + bandit security scan
```

Copy `.env.example` → `.env` and fill in `OPENROUTER_API_KEY` and `POSTGRES_PASSWORD` before running.

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | — | `postgresql+asyncpg://...` (async URL; sync rewrite happens internally) |
| `POSTGRES_PASSWORD` | Yes | — | Postgres password for local dev |
| `OPENROUTER_API_KEY` | Yes | — | OpenRouter API key |
| `API_KEYS` | No | `""` (no auth) | Comma-separated API keys; `X-API-Key` header required when set |
| `OPENROUTER_MODEL` | No | `anthropic/claude-sonnet-4-6` | LLM model via OpenRouter |
| `OPENROUTER_BASE_URL` | No | `https://openrouter.ai/api/v1` | OpenRouter API base URL |
| `OPENROUTER_SITE_URL` | No | `https://aerorag.dev` | Referer header for OpenRouter |
| `EMBEDDING_MODEL` | No | `sentence-transformers/all-mpnet-base-v2` | HuggingFace embedding model |
| `EMBEDDING_DIMENSION` | No | `768` | Embedding vector dimension |
| `RETRIEVER_TOP_K` | No | `5` | Number of chunks retrieved per query |
| `RETRIEVER_SCORE_THRESHOLD` | No | `0.5` | Minimum similarity score for retrieval |
| `LLM_TIMEOUT` | No | `60` | LLM request timeout in seconds |
| `DB_POOL_SIZE` | No | `5` | pgvector connection pool size |
| `DB_MAX_OVERFLOW` | No | `10` | pgvector max overflow connections |
| `RATE_LIMIT` | No | `20/minute` | Per-IP rate limit (slowapi) |
| `CORS_ORIGINS` | No | `["http://localhost:3000"]` | Allowed CORS origins |
| `LOG_LEVEL` | No | `INFO` | Log level |

Run a single test file or test:
```bash
.venv/bin/pytest tests/test_api.py -k "test_health_ok" -v
```

Run the ingestion pipeline directly:
```bash
python -m ingestion.pipeline --source easa   # or faa, or all
```

## Architecture

### Request flow

`POST /v1/query` → SecurityHeadersMiddleware → correlation_id_middleware → `verify_api_key` (API key check) → `app/adapters/inbound/api/routers.py` → `RagQueryService.answer()` (application layer) → `VectorStorePort.search()` fetches top-k chunks → `ChatModelPort.generate()` via OpenRouter LLM (with tenacity retry on transient errors) → domain `Answer` with citations → `QueryResponse` Pydantic schema.

Wiring happens in `app/main.py` lifespan: outbound adapters (pgvector, OpenRouter) are instantiated and injected into `RagQueryService`. The query service is **synchronous** (LangChain/PGVector uses psycopg, not asyncpg) and is invoked via `asyncio.run_in_executor` to avoid blocking the event loop.

### Sync vs. async split

- All API handlers are `async def` — the app is async FastAPI.
- The pgvector store (LangChain `PGVector`) uses a **sync** `postgresql+psycopg://` connection string; `app/adapters/outbound/langchain_vectorstore.py:sync_connection_string()` rewrites the async URL for this purpose.
- The `DATABASE_URL` env var must always be `postgresql+asyncpg://...` — the sync rewrite happens internally.

### Embedding model

`sentence-transformers/all-mpnet-base-v2` (768-dim) runs locally on CPU. The model is downloaded to the HuggingFace cache at startup; first run is slow. CI uses the smaller `all-MiniLM-L6-v2` to cut build time.

### Ingestion pipeline

`ingestion/pipeline.py` chunks documents at 512 tokens (64-token overlap) and upserts to the `aviation_docs` pgvector collection. Idempotency is enforced via a `content_hash` field in chunk metadata — chunks whose hash already exists in the store are skipped.

## Key modules

| Path | Role |
|---|---|
| `app/main.py` | Composition root — FastAPI lifespan, v1 router, rate limiting (slowapi) |
| `app/config.py` | `Settings` (pydantic-settings) — all env vars validated at startup |
| `app/middleware.py` | SecurityHeadersMiddleware, correlation ID injection, structured request logging |
| `app/domain/models.py` | Pure dataclasses: `SourceUrl`, `DocumentChunk`, `Answer`, `RetrievedChunk`, `HealthStatus` |
| `app/domain/exceptions.py` | `RagChainNotReadyError`, `LLMGenerationError`, `UnknownIngestionSourceError`, `AuthenticationError` |
| `app/domain/prompts.py` | Citation-enforcing system prompt |
| `app/ports/vector_store.py` | `VectorStorePort` — Protocol for search, add, dedup, ping |
| `app/ports/chat_model.py` | `ChatModelPort` — Protocol for LLM generation |
| `app/ports/chunker.py` | `ChunkerPort` — Protocol for document splitting |
| `app/ports/document_loader.py` | `DocumentLoaderPort` — Protocol for document loading |
| `app/application/query_service.py` | `RagQueryService` — orchestrates retrieval + LLM generation |
| `app/application/ingestion_service.py` | `IngestionService` — orchestrates load + chunk + dedup + store |
| `app/adapters/outbound/langchain_vectorstore.py` | pgvector adapter (`VectorStorePort`) |
| `app/adapters/outbound/openrouter_chat_model.py` | OpenRouter LLM adapter (`ChatModelPort`) |
| `app/adapters/outbound/langchain_chunker.py` | Text splitter adapter (`ChunkerPort`) |
| `app/adapters/outbound/pdf_document_loader.py` | PDF loader adapter (`DocumentLoaderPort`) |
| `app/adapters/inbound/api/routers.py` | FastAPI endpoints (`/v1/query`, `/health`) |
| `app/adapters/inbound/api/auth.py` | `verify_api_key` — FastAPI dependency for API key validation |
| `app/adapters/inbound/api/schemas.py` | Pydantic request/response models |
| `app/adapters/inbound/api/dependencies.py` | FastAPI DI for `RagQueryService` |
| `app/adapters/inbound/api/error_handlers.py` | Maps domain exceptions to HTTP status codes |
| `ingestion/pipeline.py` | CLI entry point — wires adapters → `IngestionService` |
| `ingestion/sources/` | Document source definitions (`SourceUrl` dataclasses) |
| `ingestion/dags/` | Airflow DAG for daily corpus refresh |

## Conventions

- **Type hints everywhere** — `mypy --strict` must pass, no `Any` (except in `tests/`)
- **ruff-format** for formatting (not black), **ruff** for linting; line length 100
- **No secrets in code** — detect-secrets baseline enforced via pre-commit
- All API endpoints under `/v1/` prefix
- `structlog` for structured JSON logging — use `logger.bind(request_id=...)` for correlation
- `X-Request-ID` header is accepted and echoed back in the response for tracing
- LLM calls use tenacity retry with exponential backoff (3 attempts on RateLimit/Connection/Timeout errors)
- DB connection pool uses `pool_pre_ping=True` and `pool_recycle=3600` for resilience
- `SecurityHeadersMiddleware` injects HSTS, nosniff, DENY frame, XSS protection, and Referrer-Policy on every response
- `X-API-Key` header is required when `API_KEYS` env var is set (non-empty)

## Testing

```bash
pytest tests/test_api.py       # API tests (mocked chain/vectorstore)
pytest tests/test_pipeline.py  # pipeline wiring tests
pytest tests/test_domain.py    # domain model + prompt unit tests
pytest tests/test_application_query_service.py     # query service unit tests
pytest tests/test_application_ingestion_service.py  # ingestion service unit tests
pytest tests/test_adapters_inbound_api.py           # API schema + error handler tests
pytest tests/test_adapters_langchain_vectorstore.py # pgvector adapter tests
pytest tests/test_adapters_openrouter_chat_model.py # LLM adapter tests
pytest tests/test_adapters_langchain_chunker.py     # chunker adapter tests
pytest tests/test_adapters_pdf_document_loader.py   # PDF loader adapter tests
```

Integration tests spin a real `pgvector/pgvector:pg16` container via `testcontainers`. They are slower (~20s) but are the source of truth for retrieval correctness. The session-scoped `postgres_container` fixture in `tests/conftest.py` is shared across all integration tests.

Coverage must stay at or above **80%** (`fail_under = 80` in `pyproject.toml`).

## Deployment

### CD pipeline

The CD workflow (`.github/workflows/cd.yml`) triggers automatically after CI passes on `main`. It builds the Docker image and pushes it to GitHub Container Registry:

```
ghcr.io/seydinabane/aerorag:latest
ghcr.io/seydinabane/aerorag:sha-<short-sha>
```

The image embeds the HuggingFace embedding model — no network access needed at startup. Docker layer caching (`type=gha`) keeps re-builds fast after the first run.

### Running the published image

```bash
docker pull ghcr.io/seydinabane/aerorag:latest
docker run -p 8000:8000 \
  -e OPENROUTER_API_KEY=... \
  -e DATABASE_URL=postgresql+asyncpg://... \
  ghcr.io/seydinabane/aerorag:latest
```

### Fly.io deployment

The CD workflow also includes a Fly.io deploy job. Add `FLY_API_TOKEN` as a GitHub repository secret to enable automatic deploys after CI passes on `main`:

```bash
fly auth token   # generates the token to add as FLY_API_TOKEN secret
```

The `fly.toml` at repo root configures a `performance-2x` VM with health checks and auto-scaling (0–3 instances).

### Other deployment targets (not yet automated)

**Render** — set up a web service pointing to the GHCR image, copy the Deploy Hook URL into a `RENDER_DEPLOY_HOOK_URL` secret, then append:
```yaml
- run: curl -fsSL "${{ secrets.RENDER_DEPLOY_HOOK_URL }}"
```

**VPS / SSH** — store `SSH_HOST`, `SSH_USER`, `SSH_KEY` as secrets, then append:
```yaml
- uses: appleboy/ssh-action@v1
  with:
    host: ${{ secrets.SSH_HOST }}
    username: ${{ secrets.SSH_USER }}
    key: ${{ secrets.SSH_KEY }}
    script: |
      docker pull ghcr.io/${{ github.repository }}:latest
      docker compose -f /opt/aerorag/infra/docker-compose.yml up -d app
```

## Adding a new document source

1. Create `ingestion/sources/your_source.py` defining a `list[SourceUrl]`.
2. Register it in `ingestion/pipeline.py` `SOURCES` dict using `PdfUrlDocumentLoader`.
3. Add a test in `tests/test_pipeline.py`.
4. Update the Airflow DAG if the source needs a different refresh schedule.
