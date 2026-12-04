from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.services.ingestion_gateway.routes import router
from ai_recon.shared.health import create_health_app


def create_ingestion_app(
    session_factory: sessionmaker[Session],
) -> FastAPI:
    app = create_health_app("ingestion-gateway")

    app.state.session_factory = session_factory

    app.include_router(router)

    return app


# Preserve the existing health-check application.
app = create_health_app("ingestion-gateway")
