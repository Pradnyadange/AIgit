DEVAGENT_DIR := backend/server
TESTS_DIR    := backend/server/devagent/tests
PYTHON       := python

.PHONY: dev dev-local test lint migrate migrate-dry eval clean help

dev:
	docker compose up devagent redis rq-worker chromadb

dev-local:
	cd $(DEVAGENT_DIR) && uvicorn app:app --reload --port 8000

test: lint
	$(PYTHON) -m pytest $(TESTS_DIR) -v --tb=short

lint:
	$(PYTHON) -m ruff check backend/server/devagent/ backend/server/app.py
	$(PYTHON) -m mypy backend/server/devagent/ backend/server/app.py --ignore-missing-imports

migrate:
	$(PYTHON) -m alembic upgrade head

migrate-dry:
	$(PYTHON) scripts/migrate_sqlite_to_supabase.py --dry-run

eval:
	$(PYTHON) evals/rag_eval.py

help:
	@grep -E '^##' Makefile | sed 's/## /  /'
