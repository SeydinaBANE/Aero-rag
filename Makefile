PYTHON := .venv/bin/python
PYTEST := .venv/bin/pytest
UVICORN := .venv/bin/uvicorn
PRE_COMMIT := .venv/bin/pre-commit

.PHONY: setup lint test run docker-up docker-down seed audit

setup:
	[ -d .venv ] || uv venv && uv pip install -e ".[dev]" && $(PRE_COMMIT) install

lint:
	SKIP=no-commit-to-branch $(PRE_COMMIT) run --all-files

test:
	$(PYTEST) --cov=app --cov=ingestion --cov-report=term-missing -v

run:
	$(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000

docker-up:
	docker compose -f infra/docker-compose.yml --env-file .env up -d

docker-down:
	docker compose -f infra/docker-compose.yml --env-file .env down -v

seed:
	$(PYTHON) scripts/seed_db.py

audit:
	.venv/bin/pip-audit
	.venv/bin/bandit -r app/ ingestion/ -ll
