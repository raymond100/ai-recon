from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.services.ingestion_gateway.dependencies import get_tenant_id
from ai_recon.services.ingestion_gateway.main import create_ingestion_app
from ai_recon.shared.models import Document, DocumentVersion


def test_create_document_returns_persisted_document_and_version(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_id = uuid4()

    app = create_ingestion_app(db_session_factory)
    app.dependency_overrides[get_tenant_id] = lambda: tenant_id

    with TestClient(app) as client:
        response = client.post(
            "/documents",
            json={
                "original_filename": "invoice.pdf",
                "storage_key": "documents/invoice.pdf",
                "sha256": "a" * 64,
            },
        )

    assert response.status_code == 201

    body = response.json()
    assert body["document_id"]
    assert body["document_version_id"]

    with db_session_factory() as session:
        document = session.scalars(
            select(Document).where(
                Document.id == body["document_id"],
                Document.tenant_id == tenant_id,
            )
        ).one()

        version = session.scalars(
            select(DocumentVersion).where(
                DocumentVersion.id == body["document_version_id"],
                DocumentVersion.document_id == document.id,
            )
        ).one()

        assert version.version_number == 1
