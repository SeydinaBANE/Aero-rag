# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project scaffold: FastAPI + pgvector + LangChain RAG
- OpenRouter integration for LLM generation
- Ingestion pipeline for EASA and FAA PDF documents
- Airflow DAG for daily corpus refresh
- Docker Compose setup with pgvector
- pre-commit hooks: ruff, mypy, bandit, detect-secrets
- GitHub Actions CI: lint + security scan + tests
