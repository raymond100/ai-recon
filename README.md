# AI Reconciliation Platform

Initial development scaffold for the event-driven, tenant-aware reconciliation platform. The repository contains health-only service entry points and infrastructure configuration; business behavior is intentionally deferred.

## Requirements

- Docker Desktop or Docker Engine with Docker Compose v2
- Python 3.12+
- uv

## Start the development environment

1. Copy .env.example to .env. The included credentials are for local development only.
2. Run make up to start PostgreSQL, Redis, and the four application containers.
3. Run make logs to follow the services.
4. Check the local API health endpoints:
   - Ingestion Gateway: http://localhost:8001/health
   - Triage/Ops API: http://localhost:8004/health

The Extraction Worker and Reconciliation Engine are internal containers and are not published to the host. All four containers expose an internal health endpoint for Compose health checks.

Common commands:

- make up — start infrastructure and applications
- make down — stop containers; PostgreSQL data volume is preserved
- make build — build application images
- make logs — follow container logs
- make test — run pytest locally
- make lint — run Ruff checks and formatting validation
- make typecheck — run strict mypy
- make check — run lint, type checking, and tests
- make migrate — apply Alembic migrations
- make migrate-revision MESSAGE="description" — create a migration revision

## Run a service from an IDE

Start only infrastructure with make infra-up. Create a local Python environment with uv sync --group dev, then configure the IDE interpreter to use .venv and set environment variables from .env. For IDE processes, use these host URLs:

- PostgreSQL: postgresql+psycopg://ai_recon:ai_recon_dev_only@localhost:5432/ai_recon
- Redis: redis://localhost:6379/0

Run an API service with uv run uvicorn ai_recon.services.ingestion_gateway.main:app --reload --port 8001. The other health-only ASGI entry points are:

- ai_recon.services.extraction_worker.main:app
- ai_recon.services.reconciliation_engine.main:app
- ai_recon.services.triage_ops.main:app

The extraction worker entry point is a health-only placeholder. It does not consume events. Reconciliation and extraction behavior are intentionally out of this scaffolding scope.

## Database migrations

Alembic is configured with an empty SQLAlchemy metadata base. Add models and reviewed migrations as domain contracts are implemented. Apply locally with make migrate. The initial database contains no application tables.

## Quality checks

Run make check before opening a pull request. CI runs Ruff, strict mypy, pytest, Docker Compose configuration validation, and application image builds. Dependency ranges live in pyproject.toml. Run uv lock and commit uv.lock when dependencies are changed or initially resolved for the project.

## Architecture boundaries

Services share the ai_recon.shared package only. A service must not import another service's implementation. Domain rules belong in versioned Domain Packs. The Reconciliation Engine has no LLM dependency. Tenant identity and all tenant-owned data access must be derived from trusted server context when those features are implemented.

See docs/PROJECT_PLAN.md and docs/design/ for the approved planning baseline.
