from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.services.ingestion_gateway.document_ingestion import (
    DocumentIngestionService,
)
from ai_recon.shared.models import Document, DocumentVersion


def test_ingest_document_creates_document_and_first_version(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_id = uuid4()

    with db_session_factory() as session:
        service = DocumentIngestionService(session)

        document, version = service.ingest(
            tenant_id=tenant_id,
            original_filename="invoice.pdf",
            storage_key="documents/invoice.pdf",
            sha256="a" * 64,
        )

        assert document.id is not None
        assert document.tenant_id == tenant_id

        assert version.id is not None
        assert version.document_id == document.id
        assert version.version_number == 1

        assert session.get(Document, document.id) is not None
        assert session.get(DocumentVersion, version.id) is not None


def test_ingestion_failure_does_not_commit_document(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_id = uuid4()

    with db_session_factory() as session:
        service = DocumentIngestionService(session)

        with patch.object(
            service.document_version_repository,
            "create_for_document",
            side_effect=ValueError("Version creation failed"),
        ):
            with pytest.raises(ValueError):
                service.ingest(
                    tenant_id=tenant_id,
                    original_filename="invoice.pdf",
                    storage_key="documents/invoice.pdf",
                    sha256="a" * 64,
                )

        session.rollback()

        document_count = session.scalar(
            select(func.count()).select_from(Document).where(Document.tenant_id == tenant_id)
        )

        assert document_count == 0


def test_ingestion_commits_document_and_first_version(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_id = uuid4()

    # Session and transaction are committed when this block exits.
    with db_session_factory.begin() as session:
        service = DocumentIngestionService(session)

        document, version = service.ingest(
            tenant_id=tenant_id,
            original_filename="invoice.pdf",
            storage_key="documents/invoice.pdf",
            sha256="a" * 64,
        )

        document_id = document.id
        version_id = version.id

    # Verify persistence using a completely new session.
    with db_session_factory() as session:
        persisted_document = session.get(Document, document_id)
        persisted_version = session.get(DocumentVersion, version_id)

        assert persisted_document is not None
        assert persisted_document.tenant_id == tenant_id

        assert persisted_version is not None
        assert persisted_version.document_id == document_id
        assert persisted_version.version_number == 1
