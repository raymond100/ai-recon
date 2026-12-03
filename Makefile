SHELL := /bin/sh
.DEFAULT_GOAL := help

.PHONY: help up infra-up down infra-down build logs ps test lint typecheck check migrate migrate-revision

help:
	@printf '%s\n' 'up              Start infrastructure and all application containers' \
	  'infra-up        Start PostgreSQL and Redis only' \
	  'down            Stop all containers and preserve database volume' \
	  'infra-down      Stop infrastructure containers' \
	  'build           Build application images' \
	  'logs            Follow container logs' \
	  'ps              Show service status' \
	  'test            Run pytest' \
	  'lint            Run Ruff lint and format checks' \
	  'typecheck       Run strict mypy' \
	  'check           Run lint, typecheck, and tests' \
	  'migrate         Apply database migrations' \
	  'migrate-revision Create a migration (MESSAGE="description")'

up:
	docker compose up --build -d

infra-up:
	docker compose up -d postgres redis

down:
	docker compose down

infra-down:
	docker compose stop postgres redis

build:
	docker compose build

logs:
	docker compose logs -f --tail=100

ps:
	docker compose ps

test:
	uv run --group dev --env-file .env pytest -v

lint:
	uv run --group dev ruff check .
	uv run --group dev ruff format --check .

typecheck:
	uv run --group dev mypy src tests

check: lint typecheck test

migrate:
	uv run alembic upgrade head

migrate-revision:
	@test -n "$(MESSAGE)" || (echo 'Set MESSAGE="migration description"' && exit 2)
	uv run alembic revision --autogenerate -m "$(MESSAGE)"
