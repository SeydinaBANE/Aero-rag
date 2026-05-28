# AeroRAG — Claude Code Guide

## Project

RAG API that answers natural-language questions about aviation regulations (EASA, FAA, NOTAM) with cited answers. Built with FastAPI + pgvector + LangChain, using **OpenRouter** as the LLM provider.

## Running locally

```bash
make setup          # create venv, install deps, install pre-commit hooks
make docker-up      # start Postgres/pgvector
make seed           # populate DB with sample docs
make run            # start FastAPI on :8000
make test           # run pytest with coverage
```

Copy `.env.example` → `.env` and fill in `OPENROUTER_API_KEY` and `POSTGRES_PASSWORD` before running.

## Key modules

| Path | Role |
|---|---|
| `app/main.py` | FastAPI app, lifespan, v1 router |
| `app/config.py` | `Settings` (pydantic-settings) — all env vars validated at startup |
| `app/models.py` | `QueryRequest`, `QueryResponse`, `SourceDocument` schemas |
| `app/middleware.py` | Correlation ID injection, structured request logging |
| `app/rag/chain.py` | LangChain `create_retrieval_chain` with OpenRouter |
| `app/rag/retriever.py` | Async pgvector retriever (top-k + score threshold) |
| `app/rag/prompts.py` | Citation-enforcing system prompt |
| `ingestion/pipeline.py` | chunk → embed → upsert to pgvector (idempotent) |
| `ingestion/loaders/` | PDF loaders for EASA and FAA sources |
| `ingestion/dags/` | Airflow DAG for daily corpus refresh |

## Conventions

- **Type hints everywhere** — `mypy --strict` must pass, no `Any`
- **ruff-format** for formatting (not black), **ruff** for linting
- **No secrets in code** — detect-secrets baseline enforced via pre-commit
- All endpoints under `/v1/` prefix for forward compatibility
- Async everywhere: `async def`, `asyncpg`, async SQLAlchemy
- `structlog` for structured JSON logging — use `logger.bind(request_id=...)` for correlation

## Testing

```bash
pytest tests/test_api.py       # API tests (mocked OpenRouter)
pytest tests/test_pipeline.py  # integration (real Postgres via testcontainers)
pytest tests/test_chain.py     # RAG chain unit tests
```

Integration tests spin a real pgvector container via `testcontainers`. They are slower (~20s) but are the source of truth for retrieval correctness.

## Adding a new document source

1. Create `ingestion/loaders/your_source.py` implementing `load() -> list[Document]`
2. Register it in `ingestion/pipeline.py` `SOURCES` dict
3. Add a test in `tests/test_pipeline.py`
4. Update the Airflow DAG if the source needs a different refresh schedule
