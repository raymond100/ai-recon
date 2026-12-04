from uuid import uuid4

import pytest
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.shared.models import Document, DocumentVersion
from ai_recon.shared.repositories import DocumentVersionRepository


def test_get_by_id_enforces_tenant_isolation(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_a_id = uuid4()
    tenant_b_id = uuid4()

    with db_session_factory() as session:
        document = Document(tenant_id=tenant_a_id)
        session.add(document)
        session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_number=1,
            original_filename="invoice.pdf",
            storage_key="documents/invoice.pdf",
            sha256="a" * 64,
        )
        session.add(version)
        session.flush()

        repository = DocumentVersionRepository(session)

        # The owning tenant can retrieve the version.
        assert repository.get_by_id(version.id, tenant_a_id) is not None

        # Another tenant cannot retrieve it.
        assert repository.get_by_id(version.id, tenant_b_id) is None


def test_create_version_for_owned_document(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_id = uuid4()

    with db_session_factory() as session:
        document = Document(tenant_id=tenant_id)
        session.add(document)
        session.flush()

        repository = DocumentVersionRepository(session)

        version = repository.create_for_document(
            document_id=document.id,
            tenant_id=tenant_id,
            original_filename="invoice.pdf",
            storage_key="documents/invoice.pdf",
            sha256="a" * 64,
        )

        assert version.id is not None
        assert version.document_id == document.id
        assert version.version_number == 1


def test_create_version_rejects_another_tenants_document(
    db_session_factory: sessionmaker[Session],
) -> None:
    with db_session_factory() as session:
        document = Document(tenant_id=uuid4())
        session.add(document)
        session.flush()

        repository = DocumentVersionRepository(session)

        with pytest.raises(ValueError):
            repository.create_for_document(
                document_id=document.id,
                tenant_id=uuid4(),
                original_filename="invoice.pdf",
                storage_key="documents/invoice.pdf",
                sha256="a" * 64,
            )


def test_create_versions_assigns_sequential_numbers(
    db_session_factory: sessionmaker[Session],
) -> None:
    with db_session_factory() as session:
        document = Document(tenant_id=uuid4())
        session.add(document)
        session.flush()

        repository = DocumentVersionRepository(session)

        first = repository.create_for_document(
            document_id=document.id,
            tenant_id=document.tenant_id,
            original_filename="invoice.pdf",
            storage_key="documents/invoice-v1.pdf",
            sha256="a" * 64,
        )

        second = repository.create_for_document(
            document_id=document.id,
            tenant_id=document.tenant_id,
            original_filename="invoice.pdf",
            storage_key="documents/invoice-v2.pdf",
            sha256="b" * 64,
        )

        assert first.version_number == 1
        assert second.version_number == 2
