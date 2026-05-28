# AeroRAG — TODO

## MVP (in progress)

- [x] Project scaffold (pyproject.toml, Makefile, .gitignore, .editorconfig)
- [x] Docker setup (Dockerfile multi-stage, docker-compose, override)
- [x] pre-commit config (ruff, mypy, bandit, detect-secrets)
- [x] GitHub Actions CI
- [x] FastAPI app (main, config, models, middleware, rag/)
- [x] Ingestion pipeline (loaders, pipeline, Airflow DAG)
- [x] Test suite (unit + integration)
- [ ] Seed script with real EASA sample PDF
- [ ] README with architecture diagram

## Short-term improvements

- [ ] Streaming SSE on `POST /v1/query`
- [ ] Rate limiting tuning (per-API-key instead of per-IP)
- [ ] Request correlation IDs surfaced in response headers
- [ ] OpenTelemetry traces (LLM latency observability)
- [ ] MLflow integration for embedding model tracking

## Stretch goals

- [ ] Terraform: AWS ECS + RDS + ECR
- [ ] GitHub Actions release workflow (tag → Docker → ECR)
- [ ] LangSmith / Helicone for RAG quality monitoring
- [ ] Multi-agent: LangGraph supervisor for multi-doc cross-referencing
- [ ] MCP server exposing `/query` as a tool
