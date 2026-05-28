# AeroRAG ✈️

> Aviation Regulatory Intelligence — RAG-powered Q&A API with source citations

[![CI](https://github.com/SeydinaBANE/aerorag/actions/workflows/ci.yml/badge.svg)](https://github.com/SeydinaBANE/aerorag/actions/workflows/ci.yml)
[![CD](https://github.com/SeydinaBANE/aerorag/actions/workflows/cd.yml/badge.svg)](https://github.com/SeydinaBANE/aerorag/actions/workflows/cd.yml)
[![Python](https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3-1C3C3C?logo=langchain&logoColor=white)](https://langchain.com/)
[![pgvector](https://img.shields.io/badge/pgvector-PostgreSQL-336791?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://ghcr.io/seydinabane/aerorag)
[![Coverage](https://img.shields.io/badge/coverage-%E2%89%A580%25-brightgreen)](https://github.com/SeydinaBANE/aerorag)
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
    │  pgvector (Postgres)  │  ← HuggingFace embeddings (CPU)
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
| Embeddings | `sentence-transformers/all-mpnet-base-v2` (768-dim, CPU) |
| Vector DB | pgvector (PostgreSQL 16) |
| Orchestration | Apache Airflow |
| Infra | Docker multi-stage + docker-compose |
| Quality | ruff · mypy strict · bandit · pre-commit |
| CI | GitHub Actions (lint + security + tests) |
| CD | GitHub Actions → GHCR (`ghcr.io/seydinabane/aerorag`) |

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
make test    # 17 tests, ≥80% coverage gate
make lint    # ruff + mypy + bandit + detect-secrets
make audit   # pip-audit + bandit security scan
```

---

## Docker

### Pull the published image

```bash
docker pull ghcr.io/seydinabane/aerorag:latest
docker run -p 8000:8000 \
  -e OPENROUTER_API_KEY=sk-... \
  -e DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/aerorag \
  ghcr.io/seydinabane/aerorag:latest
```

The image pre-bakes the HuggingFace embedding model — no internet access required at startup.

### Build locally

```bash
docker compose -f infra/docker-compose.yml --env-file .env up -d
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
├── tests/               # 17 tests (unit + integration)
├── infra/               # Dockerfile (multi-stage), docker-compose
├── scripts/seed_db.py   # dev seed data
├── .github/workflows/   # ci.yml + cd.yml
├── Makefile
└── pyproject.toml
```

---

## Environment variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENROUTER_API_KEY` | ✅ | — | OpenRouter API key |
| `POSTGRES_PASSWORD` | ✅ | — | Postgres password (docker-compose only) |
| `DATABASE_URL` | ✅ | — | `postgresql+asyncpg://user:pass@host:5432/db` |
| `OPENROUTER_MODEL` | — | `anthropic/claude-sonnet-4-6` | LLM model via OpenRouter |
| `EMBEDDING_MODEL` | — | `sentence-transformers/all-mpnet-base-v2` | HuggingFace embedding model |
| `RETRIEVER_TOP_K` | — | `5` | Number of chunks retrieved per query |
| `RETRIEVER_SCORE_THRESHOLD` | — | `0.5` | Minimum similarity score to include a chunk |
| `RATE_LIMIT` | — | `20/minute` | Per-IP rate limit |
| `CORS_ORIGINS` | — | `["http://localhost:3000"]` | Allowed CORS origins |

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
