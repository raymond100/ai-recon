from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ai_recon.shared.models import Document, DocumentVersion


def test_document_can_have_a_document_version(
    db_session_factory: sessionmaker[Session],
) -> None:
    tenant_id = uuid4()

    with db_session_factory() as session:
        document = Document(tenant_id=tenant_id)
        session.add(document)
        session.flush()

        version = DocumentVersion(
            document_id=document.id,
            version_number=1,
            original_filename="invoice.pdf",
            storage_key="documents/invoice-123.pdf",
            sha256="a" * 64,
        )
        session.add(version)
        session.commit()

        assert version.document_id == document.id
        assert version.version_number == 1
        assert version.original_filename == "invoice.pdf"


def test_document_can_have_multiple_versions(
    db_session_factory: sessionmaker[Session],
) -> None:
    with db_session_factory() as session:
        document = Document(tenant_id=uuid4())
        session.add(document)
        session.flush()

        versions = [
            DocumentVersion(
                document_id=document.id,
                version_number=1,
                original_filename="invoice_v1.pdf",
                storage_key="documents/invoice-v1.pdf",
                sha256="a" * 64,
            ),
            DocumentVersion(
                document_id=document.id,
                version_number=2,
                original_filename="invoice_v2.pdf",
                storage_key="documents/invoice-v2.pdf",
                sha256="b" * 64,
            ),
        ]

        session.add_all(versions)
        session.commit()

        assert len(versions) == 2
        assert versions[0].document_id == versions[1].document_id


def test_document_cannot_have_duplicate_version_numbers(
    db_session_factory: sessionmaker[Session],
) -> None:
    with db_session_factory() as session:
        document = Document(tenant_id=uuid4())
        session.add(document)
        session.flush()

        session.add_all(
            [
                DocumentVersion(
                    document_id=document.id,
                    version_number=1,
                    original_filename="invoice_a.pdf",
                    storage_key="documents/invoice-a.pdf",
                    sha256="a" * 64,
                ),
                DocumentVersion(
                    document_id=document.id,
                    version_number=1,
                    original_filename="invoice_b.pdf",
                    storage_key="documents/invoice-b.pdf",
                    sha256="b" * 64,
                ),
            ]
        )

        with pytest.raises(IntegrityError):
            session.commit()


def test_different_documents_can_have_same_version_number(
    db_session_factory: sessionmaker[Session],
) -> None:
    with db_session_factory() as session:
        document_a = Document(tenant_id=uuid4())
        document_b = Document(tenant_id=uuid4())

        session.add_all([document_a, document_b])
        session.flush()

        version_a = DocumentVersion(
            document_id=document_a.id,
            version_number=1,
            original_filename="invoice_a.pdf",
            storage_key="documents/invoice-a.pdf",
            sha256="a" * 64,
        )

        version_b = DocumentVersion(
            document_id=document_b.id,
            version_number=1,
            original_filename="invoice_b.pdf",
            storage_key="documents/invoice-b.pdf",
            sha256="b" * 64,
        )

        session.add_all([version_a, version_b])
        session.commit()

        assert version_a.version_number == version_b.version_number
        assert version_a.document_id != version_b.document_id
