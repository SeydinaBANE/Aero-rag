# AeroRAG — TODO

## MVP ✅

- [x] Project scaffold (pyproject.toml, Makefile, .gitignore, .editorconfig)
- [x] Docker setup (Dockerfile multi-stage, docker-compose, override)
- [x] pre-commit config (ruff, mypy, bandit, detect-secrets)
- [x] GitHub Actions CI (lint + security + tests, uv cache, 80% coverage gate)
- [x] GitHub Actions CD (build + push to GHCR on CI success)
- [x] FastAPI app (main, config, models, middleware, rag/)
- [x] Ingestion pipeline (loaders, pipeline, Airflow DAG)
- [x] Test suite (17 tests — unit + integration)
- [x] README with architecture diagram
- [x] `X-Request-ID` correlation header surfaced in responses

## Short-term improvements

- [ ] Streaming SSE on `POST /v1/query`
- [ ] Rate limiting per-API-key instead of per-IP
- [ ] OpenTelemetry traces (LLM latency observability)
- [ ] LangSmith / Helicone for RAG quality monitoring
- [ ] MLflow integration for embedding model tracking
- [ ] Seed script with real EASA sample PDF

## Stretch goals

- [ ] Terraform: AWS ECS + RDS + ECR
- [ ] Multi-agent: LangGraph supervisor for multi-doc cross-referencing
- [ ] MCP server exposing `/query` as a tool
