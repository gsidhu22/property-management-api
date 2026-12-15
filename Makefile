PY := .venv/bin/python
PIP := .venv/bin/pip

.PHONY: setup db db-down migrate run seed sync test lint format samples

setup:            ## Create the virtualenv, install deps and copy .env
	python3 -m venv .venv
	$(PIP) install -r requirements-dev.txt
	[ -f .env ] || cp .env.example .env

db:               ## Start PostgreSQL in Docker
	docker compose up -d --wait

db-down:          ## Stop PostgreSQL
	docker compose down

migrate:
	$(PY) manage.py migrate

run:              ## Start the API on http://localhost:8000
	$(PY) manage.py runserver

seed:             ## Create demo superuser + sample data
	$(PY) manage.py seed_demo

sync:             ## Recalculate unit statuses (run daily in production)
	$(PY) manage.py sync_unit_statuses

test:
	.venv/bin/pytest

lint:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .

format:
	.venv/bin/ruff check --fix .
	.venv/bin/ruff format .

samples:          ## Regenerate docs/sample_responses.md (server must be running)
	$(PY) scripts/generate_sample_responses.py
