from fastapi import FastAPI


def create_health_app(service_name: str) -> FastAPI:
    app = FastAPI(title=service_name, docs_url=None, redoc_url=None)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "service": service_name}

    return app
