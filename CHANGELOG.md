# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- API key authentication (`X-API-Key` header, configurable via `API_KEYS` env, 401 on invalid)
- LLM retry with tenacity (exponential backoff, 3 attempts on RateLimit/Connection/Timeout errors)
- Configurable LLM timeout (`LLM_TIMEOUT`, default 60s)
- DB connection pool config (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `pool_pre_ping`)
- Security headers middleware (HSTS, nosniff, DENY frame, XSS protection, Referrer-Policy)
- Structured error logging via structlog in exception handlers
- Fly.io deployment config (`fly.toml`) with auto-scaling and health checks
- Trivy vulnerability scanner in CD pipeline
- Coverage gate enforced in CI via `--cov-fail-under=80` (dual-enforced: pyproject.toml + CI command)
- `uv.lock` for reproducible builds
- Fly.io deploy job in CD pipeline (uses `FLY_API_TOKEN` secret)

### Changed
- Refactored to hexagonal architecture (ports & adapters): `app/domain/`, `app/ports/`, `app/application/`, `app/adapters/inbound|outbound/`
- Removed dead code: old `ingestion/loaders/` (easa.py, faa.py) superseded by `PdfUrlDocumentLoader` adapter
- Fixed broken imports in `scripts/seed_db.py` and `tests/test_pipeline.py`
- Updated documentation (README, CLAUDE.md) to reflect hexagonal structure

## [0.1.0] - 2026-05-28

### Added
- FastAPI application with `/v1/query` (RAG Q&A) and `/health` endpoints
- LangChain LCEL RAG pipeline: pgvector retriever → OpenRouter LLM → cited answer
- `sentence-transformers/all-mpnet-base-v2` embeddings (768-dim, CPU, pre-baked in Docker image)
- Ingestion pipeline: EASA and FAA PDF loaders, 512-token chunks with 64-token overlap, idempotent upsert via `content_hash` metadata
- Apache Airflow DAG for daily corpus refresh
- `pydantic-settings` config with full env-var validation at startup
- Correlation ID middleware (`X-Request-ID` accepted and echoed in responses)
- Per-IP rate limiting via `slowapi` (default 20/minute)
- Multi-stage Dockerfile: HuggingFace model pre-downloaded at build time, non-root `appuser`, healthcheck
- Docker Compose setup (`infra/docker-compose.yml`) with pgvector pg16 service
- pre-commit hooks: ruff, ruff-format, mypy --strict, bandit, detect-secrets, standard file checks
- GitHub Actions CI: parallel lint/security and test jobs, uv cache, 80% coverage gate
- GitHub Actions CD: `workflow_run` trigger on CI success → build + push to GHCR (`ghcr.io/seydinabane/aerorag`)
- 17 tests: API (mocked), pipeline (unit), chain (unit), loader (unit)

### Fixed
- Docker: switched from `adduser` to `useradd` for consistent home directory creation
- Docker: pre-download HuggingFace model in builder stage to avoid network dependency at runtime
- CI: added `langchain-community` to `pyproject.toml` — `easa.py` and `faa.py` import `PyPDFLoader` from that package; missing dep caused `ModuleNotFoundError` on every test run
- CI: skip `no-commit-to-branch` pre-commit hook in GitHub Actions (`SKIP: no-commit-to-branch`) to prevent quality job failures on pushes to `main`
- CI: removed unused postgres service from test job (all tests mock the DB)
- CI: replaced `cache: pip` with `actions/cache` on `~/.cache/uv` — uv does not use pip's cache directory
- CI: added `needs: quality` to test job to avoid running tests on code that fails linting
- Pipeline: moved source-name validation before `PGVector` instantiation — `PGVector.__init__` connects to Postgres immediately, so an unknown source name previously triggered a real connection attempt instead of the expected `ValueError`
- CD: added `jlumbroso/free-disk-space` step before Docker build to prevent `No space left on device` errors on GitHub-hosted runners
