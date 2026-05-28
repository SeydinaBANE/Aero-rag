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

`POST /v1/query` → `app/main.py` → `build_chain()` (LangChain) → retriever fetches top-k chunks from pgvector → OpenRouter LLM → `QueryResponse` with citations.

The `_chain` and `_vectorstore` are module-level globals populated during the FastAPI `lifespan` startup. The chain is **synchronous** (LangChain/PGVector uses psycopg, not asyncpg) and is invoked via `asyncio.run_in_executor` to avoid blocking the event loop.

### Sync vs. async split

- All API handlers are `async def` — the app is async FastAPI.
- The pgvector store (LangChain `PGVector`) uses a **sync** `postgresql+psycopg://` connection string; `app/rag/chain.py:_sync_connection_string()` rewrites the async URL for this purpose.
- The `DATABASE_URL` env var must always be `postgresql+asyncpg://...` — the sync rewrite happens internally.

### Embedding model

`sentence-transformers/all-mpnet-base-v2` (768-dim) runs locally on CPU. The model is downloaded to the HuggingFace cache at startup; first run is slow. CI uses the smaller `all-MiniLM-L6-v2` to cut build time.

### Ingestion pipeline

`ingestion/pipeline.py` chunks documents at 512 tokens (64-token overlap) and upserts to the `aviation_docs` pgvector collection. Idempotency is enforced via a `content_hash` field in chunk metadata — chunks whose hash already exists in the store are skipped.

## Key modules

| Path | Role |
|---|---|
| `app/main.py` | FastAPI app, lifespan, v1 router, rate limiting (slowapi) |
| `app/config.py` | `Settings` (pydantic-settings) — all env vars validated at startup |
| `app/models.py` | `QueryRequest`, `QueryResponse`, `SourceDocument`, `HealthResponse` |
| `app/middleware.py` | Correlation ID injection, structured request logging |
| `app/rag/chain.py` | `build_chain()` — LangChain LCEL pipeline; `build_vectorstore()` |
| `app/rag/retriever.py` | `similarity_score_threshold` retriever (top-k + score threshold) |
| `app/rag/prompts.py` | Citation-enforcing system prompt |
| `ingestion/pipeline.py` | chunk → embed → upsert, idempotent via content_hash |
| `ingestion/loaders/` | `load() -> list[Document]` per source (easa, faa) |
| `ingestion/dags/` | Airflow DAG for daily corpus refresh |

## Conventions

- **Type hints everywhere** — `mypy --strict` must pass, no `Any` (except in `tests/`)
- **ruff-format** for formatting (not black), **ruff** for linting; line length 100
- **No secrets in code** — detect-secrets baseline enforced via pre-commit
- All API endpoints under `/v1/` prefix
- `structlog` for structured JSON logging — use `logger.bind(request_id=...)` for correlation
- `X-Request-ID` header is accepted and echoed back in the response for tracing

## Testing

```bash
pytest tests/test_api.py       # API tests (mocked chain/vectorstore)
pytest tests/test_pipeline.py  # integration (real Postgres via testcontainers)
pytest tests/test_chain.py     # RAG chain unit tests
pytest tests/test_loaders.py   # loader unit tests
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

### Other deployment targets (not yet automated)

**Fly.io** — add a `fly.toml` at repo root, store `FLY_API_TOKEN` as a GitHub secret, then append to the CD job:
```yaml
- uses: superfly/flyctl-actions/setup-flyctl@master
- run: flyctl deploy --image ghcr.io/${{ github.repository }}:sha-${{ github.sha }}
  env:
    FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}
```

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

1. Create `ingestion/loaders/your_source.py` implementing `load() -> list[Document]`; set `content_hash` in each document's metadata for deduplication.
2. Register it in `ingestion/pipeline.py` `SOURCES` dict.
3. Add a test in `tests/test_pipeline.py`.
4. Update the Airflow DAG if the source needs a different refresh schedule.
