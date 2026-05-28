# AeroRAG ✈️

> Aviation Regulatory Intelligence — RAG-powered Q&A API with source citations

[![CI](https://github.com/SeydinaBANE/aerorag/actions/workflows/ci.yml/badge.svg)](https://github.com/SeydinaBANE/aerorag/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-1.x-1C3C3C?logo=langchain&logoColor=white)](https://langchain.com/)
[![pgvector](https://img.shields.io/badge/pgvector-PostgreSQL-336791?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Coverage](https://img.shields.io/badge/coverage-91%25-brightgreen)](https://github.com/SeydinaBANE/aerorag)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-FAB040?logo=pre-commit&logoColor=white)](https://pre-commit.com/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![mypy](https://img.shields.io/badge/mypy-strict-blue)](https://mypy-lang.org/)

---

## What it does

AeroRAG answers natural-language questions about aviation regulations (EASA, FAA, ICAO, NOTAM) and returns **grounded answers with source citations**. Built for airline ops teams, MRO engineers, and aviation compliance analysts.

```
POST /v1/query
{ "question": "What are the EASA Part-M maintenance requirements?" }

→ {
    "answer": "Per [EASA Part-M, p.12], maintenance must be performed by an
               approved organisation in accordance with Part-145...",
    "sources": [{ "doc": "EASA Part-M", "page": 12, "excerpt": "..." }],
    "model": "anthropic/claude-sonnet-4-6",
    "request_id": "abc-123"
  }
```

---

## Architecture

```
┌─────────────────────────────────────┐
│          FastAPI  :8000             │
│  POST /v1/query   GET /health       │
└───────────────┬─────────────────────┘
                │ LangChain LCEL
    ┌───────────▼───────────┐
    │  pgvector (Postgres)  │  ← HuggingFace embeddings
    └───────────────────────┘
                │
    ┌───────────▼───────────┐
    │   OpenRouter API      │  ← Claude / GPT-4o / ...
    └───────────────────────┘

Ingestion (Airflow @daily):
  EASA/FAA PDFs → parse → chunk(512) → embed → upsert
```

---

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI + uvicorn |
| RAG chain | LangChain LCEL |
| LLM | OpenRouter (Claude, GPT-4o…) |
| Embeddings | `sentence-transformers/all-mpnet-base-v2` |
| Vector DB | pgvector (PostgreSQL 16) |
| Orchestration | Apache Airflow |
| Infra | Docker + docker-compose |
| Quality | ruff · mypy strict · bandit · pre-commit |
| CI | GitHub Actions |

---

## Quick start

### Prerequisites

- Docker & docker-compose
- Python 3.12+
- `uv` (`pip install uv`)
- An [OpenRouter](https://openrouter.io/) API key

### Setup

```bash
git clone https://github.com/SeydinaBANE/aerorag.git
cd aerorag

cp .env.example .env
# Fill in OPENROUTER_API_KEY and POSTGRES_PASSWORD

make setup       # venv + deps + pre-commit hooks
make docker-up   # start pgvector
make seed        # load sample aviation docs
make run         # FastAPI on :8000
```

### Test a query

```bash
curl -X POST http://localhost:8000/v1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What does ICAO Annex 6 require for maintenance programmes?"}'
```

### Run tests

```bash
make test    # 24 tests, 91% coverage
make lint    # ruff + mypy + bandit + detect-secrets
make audit   # pip-audit + bandit security scan
```

---

## Project structure

```
aerorag/
├── app/
│   ├── main.py          # FastAPI app, /v1/query, /health
│   ├── config.py        # pydantic-settings (env vars)
│   ├── models.py        # QueryRequest / QueryResponse schemas
│   ├── middleware.py    # correlation ID + structured logging
│   └── rag/
│       ├── chain.py     # LangChain LCEL pipeline
│       ├── retriever.py # pgvector retriever
│       └── prompts.py   # citation-enforcing system prompt
├── ingestion/
│   ├── loaders/         # EASA + FAA PDF loaders
│   ├── pipeline.py      # chunk → embed → upsert (idempotent)
│   └── dags/            # Airflow DAG (@daily)
├── tests/               # 24 tests (unit + integration)
├── infra/               # Dockerfile, docker-compose
├── scripts/seed_db.py   # dev seed data
├── Makefile
└── pyproject.toml
```

---

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | ✅ | OpenRouter API key |
| `POSTGRES_PASSWORD` | ✅ | Postgres password |
| `DATABASE_URL` | ✅ | `postgresql+asyncpg://user:pass@host:5432/db` |
| `OPENROUTER_MODEL` | — | Default: `anthropic/claude-sonnet-4-6` |
| `EMBEDDING_MODEL` | — | Default: `sentence-transformers/all-mpnet-base-v2` |
| `RETRIEVER_TOP_K` | — | Default: `5` |
| `RATE_LIMIT` | — | Default: `20/minute` |

See `.env.example` for the full list.

---

## Roadmap

- [ ] Streaming SSE on `/v1/query`
- [ ] LangSmith / Helicone observability
- [ ] OpenTelemetry traces
- [ ] MLflow embedding model registry
- [ ] Terraform AWS (ECS + RDS + ECR)
- [ ] Multi-agent LangGraph for cross-document reasoning
- [ ] MCP server exposing `/query` as a tool

---

## License

MIT
