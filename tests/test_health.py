from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_recon.services.extraction_worker.main import app as extraction_app
from ai_recon.services.ingestion_gateway.main import app as ingestion_app
from ai_recon.services.reconciliation_engine.main import app as reconciliation_app
from ai_recon.services.triage_ops.main import app as triage_app


def assert_health(app: FastAPI, expected_service: str) -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": expected_service}


def test_ingestion_gateway_health() -> None:
    assert_health(ingestion_app, "ingestion-gateway")


def test_extraction_worker_health() -> None:
    assert_health(extraction_app, "extraction-worker")


def test_reconciliation_engine_health() -> None:
    assert_health(reconciliation_app, "reconciliation-engine")


def test_triage_ops_health() -> None:
    assert_health(triage_app, "triage-ops-api")
